from django.db import transaction
from django.utils import timezone

from production.models import ProductionOrder
from production.services import ProductionService

from commerce.models import (
    Order,
    OrderItem,
    Sale,
)

from commerce.exceptions import require

from .cart import CartService
from .pricing import lock_sale
from .sales import SaleService
from .reservations import ReservationService


class OrderService:

    @staticmethod
    @transaction.atomic
    def create_order(
        user,
        customer_name,
        request_key,
        **details,
    ):

        require(
            customer_name.strip(),
            "Informe o nome para retirada."
        )

        sale = CartService.create_sale(
            user=user,
            channel=Sale.Channel.ORDER,
            request_key=request_key,
        )

        sale = lock_sale(sale)

        order, created = Order.objects.get_or_create(
            sale=sale,
            defaults={
                "created_by": user,
                "customer_name": customer_name,
                **details,
            },
        )

        require(
            order.customer_name == customer_name
            and all(
                getattr(order, key) == value
                for key, value in details.items()
            ),
            "Identificador de encomenda já utilizado."
        )

        return order

    @staticmethod
    def _sync_draft(order):

        order.items.all().delete()

        for item in order.sale.items.select_related(
            "product"
        ):

            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                unit_price=item.unit_price,
                customization=order.customization,
                requires_production=(
                    item.product.made_to_order
                ),
            )

    @staticmethod
    def confirm_order(
        order,
        user,
        discount=0,
    ):

        SaleService.prepare_sale(
            order.sale,
            user,
            discount,
        )

        order.refresh_from_db()

        return order

    @staticmethod
    @transaction.atomic
    def start_production(order, user):

        lock_sale(
            order.sale,
            Sale.Status.PENDING,
        )

        order = (
            Order.objects
            .select_for_update()
            .get(pk=order.pk)
        )

        require(
            order.status == Order.Status.CONFIRMED,
            "A encomenda precisa estar confirmada."
        )

        items = (
            order.items
            .filter(requires_production=True)
            .select_related("product")
            .order_by("product_id")
        )

        require(
            items.exists(),
            "Nenhum item necessita de produção."
        )

        for item in items:

            item.production_order = (
                ProductionService.create_order(
                    product=item.product,
                    quantity=item.quantity,
                    user=user,
                    notes=(
                        f"{order.code} - "
                        f"{item.customization}"
                    ),
                )
            )

            item.save(
                update_fields=[
                    "production_order",
                ]
            )

        order.status = (
            Order.Status.IN_PRODUCTION
        )

        order.save()

        return order

    @staticmethod
    @transaction.atomic
    def mark_ready(order, user):

        sale = lock_sale(
            order.sale,
            Sale.Status.PENDING,
        )

        order = (
            Order.objects
            .select_for_update()
            .get(pk=order.pk)
        )

        require(
            order.status in [
                Order.Status.CONFIRMED,
                Order.Status.IN_PRODUCTION,
            ],
            "Não é possível marcar como pronta."
        )

        items = (
            order.items
            .filter(requires_production=True)
            .select_related("production_order")
        )

        for item in items:

            require(
                item.production_order
                and item.production_order.status
                == ProductionOrder.Status.COMPLETED,
                "Existem produtos em fabricação."
            )

        ReservationService.reserve_sale(
            sale,
            user,
        )

        order.status = Order.Status.READY

        order.save()

        return order

    @staticmethod
    def deliver_order(order, user):

        SaleService.complete_sale(
            order.sale,
            user,
        )

        order.refresh_from_db()

        return order

    @staticmethod
    def cancel_order(
        order,
        user,
        reason,
        request_key,
    ):

        SaleService.cancel_sale(
            order.sale,
            user,
            reason,
            request_key,
        )

        order.refresh_from_db()

        return order

    @staticmethod
    def _cancel_linked(sale, reason):

        order = (
            Order.objects
            .filter(sale=sale)
            .first()
        )

        if not order:
            return

        items = (
            order.items
            .exclude(production_order=None)
            .select_related("production_order")
        )

        for item in items:

            production = item.production_order

            if production.status not in [
                ProductionOrder.Status.COMPLETED,
                ProductionOrder.Status.CANCELLED,
            ]:

                ProductionService.cancel_order(
                    production,
                    reason=reason,
                )

        order.status = Order.Status.CANCELLED

        order.cancelled_at = timezone.now()

        order.cancellation_reason = reason

        order.save()