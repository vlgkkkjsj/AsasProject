from decimal import ROUND_HALF_UP

from django.db import transaction

from inventory.models import StockMovement
from inventory.services import InventoryService

from commerce.models import (
    Sale,
    Payment,
    Refund,
    RefundItem,
    RefundPayment,
    ZERO,
    CENT,
)

from commerce.exceptions import require

from .pricing import lock_sale, units
from .payments import paid


class RefundService:

    @staticmethod
    def _allocate(refund):

        remaining = refund.total_amount

        payments = (
            refund.sale.payments
            .select_for_update()
            .filter(
                status__in=[
                    Payment.Status.CONFIRMED,
                    Payment.Status.PARTIALLY_REFUNDED,
                ]
            )
            .order_by("-pk")
        )

        for payment in payments:

            if remaining == ZERO:
                break

            amount = min(
                remaining,
                payment.remaining_amount,
            )

            if amount <= ZERO:
                continue

            RefundPayment.objects.create(
                refund=refund,
                payment=payment,
                amount=amount,
            )

            payment.refunded_amount += amount

            if payment.remaining_amount == ZERO:

                payment.status = (
                    Payment.Status.REFUNDED
                )

            else:

                payment.status = (
                    Payment.Status.PARTIALLY_REFUNDED
                )

            payment.full_clean()

            payment.save()

            remaining -= amount

        require(
            remaining == ZERO,
            "Saldo insuficiente para o estorno."
        )

    @staticmethod
    def _line(
        refund,
        item,
        quantity,
        amount,
        return_to_stock,
        user,
    ):

        restored_cost = (
            item.unit_cost * quantity
            if return_to_stock
            else ZERO
        )

        RefundItem.objects.create(
            refund=refund,
            sale_item=item,
            quantity=quantity,
            amount=amount,
            restored_cost=restored_cost,
            return_to_stock=return_to_stock,
        )

        if return_to_stock:

            InventoryService.add_stock(
                product=item.product,
                quantity=quantity,
                user=user,
                source=StockMovement.Source.RETURN,
                reason=refund.reason,
                reference=refund.code,
            )

    @classmethod
    def refund_cancellation(
        cls,
        sale,
        user,
        reason,
        request_key,
    ):

        require(
            transaction.get_connection().in_atomic_block,
            "Utilize o serviço de cancelamento."
        )

        amount = paid(sale)

        if amount == ZERO and not sale.is_completed:

            return None

        require(
            request_key
            and not Refund.objects.filter(
                request_key=request_key
            ).exists(),
            "Estorno já registrado."
        )

        refund = Refund.objects.create(
            sale=sale,
            performed_by=user,
            reason=reason,
            total_amount=amount,
            request_key=request_key,
            kind=Refund.Kind.CANCELLATION,
        )

        if sale.is_completed:

            require(
                amount == sale.total_amount,
                "Valor de cancelamento inconsistente."
            )

            for item in sale.items.select_related(
                "product"
            ).order_by("product_id"):

                cls._line(
                    refund,
                    item,
                    item.quantity,
                    item.total_amount,
                    True,
                    user,
                )

        cls._allocate(refund)

        return refund

    @classmethod
    @transaction.atomic
    def return_item(
        cls,
        sale,
        user,
        item_id,
        quantity,
        reason,
        request_key,
        return_to_stock=True,
    ):

        sale = lock_sale(sale)

        quantity = units(quantity)

        require(
            reason.strip() and request_key,
            "Informe o motivo da devolução."
        )

        previous = Refund.objects.filter(
            request_key=request_key
        ).first()

        if previous:

            require(
                previous.sale_id == sale.pk
                and previous.kind == Refund.Kind.RETURN
                and previous.performed_by_id == user.pk
                and previous.reason == reason
                and previous.items.filter(
                    sale_item_id=item_id,
                    quantity=quantity,
                    return_to_stock=return_to_stock,
                ).exists(),
                "Identificador de devolução já utilizado."
            )

            return previous

        require(
            sale.status in [
                Sale.Status.COMPLETED,
                Sale.Status.PARTIALLY_REFUNDED,
            ],
            "A venda não permite devoluções."
        )

        item = sale.items.filter(
            pk=item_id
        ).first()

        require(
            item is not None,
            "Item não pertence à venda."
        )

        history = list(
            item.refund_items.all()
        )

        returned = sum(
            row.quantity
            for row in history
        )

        require(
            returned + quantity <= item.quantity,
            "Quantidade superior ao saldo disponível."
        )

        target = (
            item.total_amount
            * (returned + quantity)
            / item.quantity
        ).quantize(
            CENT,
            rounding=ROUND_HALF_UP,
        )

        previous_amount = sum(
            (
                row.amount
                for row in history
            ),
            ZERO,
        )

        amount = target - previous_amount

        refund = Refund.objects.create(
            sale=sale,
            performed_by=user,
            reason=reason,
            total_amount=amount,
            request_key=request_key,
            kind=Refund.Kind.RETURN,
        )

        cls._line(
            refund,
            item,
            quantity,
            amount,
            return_to_stock,
            user,
        )

        cls._allocate(refund)

        fully_returned = all(
            sum(
                row.quantity
                for row in line.refund_items.all()
            ) == line.quantity
            for line in sale.items.prefetch_related(
                "refund_items"
            )
        )

        if fully_returned:

            sale.status = Sale.Status.REFUNDED

        else:

            sale.status = (
                Sale.Status.PARTIALLY_REFUNDED
            )

        sale.save()

        return refund