from django.db import transaction
from django.utils import timezone

from commerce.models import (
    Sale,
    Order,
    ZERO,
)

from commerce.exceptions import require

from .pricing import (
    PricingService,
    lock_sale,
)

from .payments import paid

from .reservations import ReservationService


class SaleService:

    @staticmethod
    @transaction.atomic
    def prepare_sale(
        sale,
        user,
        discount=ZERO,
    ):

        sale = lock_sale(
            sale,
            Sale.Status.DRAFT,
        )

        require(
            sale.items.exists(),
            "Adicione produtos à venda."
        )

        PricingService.recalculate(
            sale,
            discount,
        )

        order = (
            Order.objects
            .filter(sale=sale)
            .first()
        )

        require(
            sale.channel != Sale.Channel.ORDER
            or order is not None,
            "Encomenda não encontrada."
        )

        sale.status = Sale.Status.PENDING

        sale.save()

        excluded = []

        if order:

            from .orders import OrderService

            OrderService._sync_draft(order)

            excluded = list(
                order.items
                .filter(requires_production=True)
                .values_list(
                    "product_id",
                    flat=True,
                )
            )

            order.status = Order.Status.CONFIRMED

            order.confirmed_at = timezone.now()

            order.save()

        ReservationService.reserve_sale(
            sale,
            user,
            exclude_products=excluded,
        )

        return sale

    @staticmethod
    @transaction.atomic
    def complete_sale(sale, user):

        sale = lock_sale(
            sale,
            Sale.Status.PENDING,
        )

        order = (
            Order.objects
            .filter(sale=sale)
            .first()
        )

        if order:

            require(
                order.status == Order.Status.READY,
                "A encomenda precisa estar pronta."
            )

        require(
            paid(sale) == sale.total_amount,
            "Ainda existe saldo pendente."
        )

        ReservationService.consume_sale(
            sale,
            user,
        )

        sale.status = Sale.Status.COMPLETED

        sale.completed_at = timezone.now()

        sale.save()

        if order:

            order.status = Order.Status.DELIVERED

            order.delivered_at = sale.completed_at

            order.save()

        return sale

    @staticmethod
    @transaction.atomic
    def cancel_sale(
        sale,
        user,
        reason,
        request_key,
    ):

        from .refunds import RefundService
        from .orders import OrderService

        sale = lock_sale(
            sale,
            Sale.Status.DRAFT,
            Sale.Status.PENDING,
            Sale.Status.COMPLETED,
        )

        require(
            reason.strip(),
            "Informe o motivo do cancelamento."
        )

        if sale.status == Sale.Status.PENDING:

            ReservationService.release_sale(
                sale,
                user,
            )

        RefundService.refund_cancellation(
            sale,
            user,
            reason,
            request_key,
        )

        OrderService._cancel_linked(
            sale,
            reason,
        )

        sale.status = Sale.Status.CANCELLED

        sale.cancelled_at = timezone.now()

        sale.cancelled_by = user

        sale.cancellation_reason = reason

        sale.save()

        return sale