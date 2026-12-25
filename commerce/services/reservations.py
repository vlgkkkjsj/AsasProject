from django.db import transaction
from django.utils import timezone

from inventory.models import StockMovement

from inventory.services import InventoryService

from commerce.models import (
    Sale,
    StockReservation,
)

from commerce.exceptions import require

from .pricing import lock_sale


class ReservationService:

    @staticmethod
    @transaction.atomic
    def reserve_sale(
        sale,
        user,
        exclude_products=(),
    ):

        sale = lock_sale(
            sale,
            Sale.Status.PENDING,
        )

        items = (
            sale.items
            .exclude(
                product_id__in=exclude_products
            )
            .select_related("product")
            .order_by("product_id")
        )

        for item in items:

            reservation, created = (
                StockReservation.objects
                .get_or_create(
                    sale_item=item,
                    defaults={
                        "quantity": item.quantity,
                    },
                )
            )

            require(
                reservation.status
                == StockReservation.Status.ACTIVE
                and reservation.quantity
                == item.quantity,
                "Reserva inconsistente."
            )

            if not created:
                continue

            InventoryService.reserve_stock(
                product=item.product,
                quantity=item.quantity,
                source=StockMovement.Source.SALE,
                user=user,
                reason="Reserva de venda",
                reference=sale.code,
            )

    @staticmethod
    @transaction.atomic
    def _close(
        sale,
        user,
        consume,
    ):

        sale = lock_sale(
            sale,
            Sale.Status.PENDING,
        )

        reservations = list(
            StockReservation.objects
            .select_for_update()
            .filter(
                sale_item__sale=sale,
                status=StockReservation.Status.ACTIVE,
            )
            .select_related(
                "sale_item__product"
            )
            .order_by(
                "sale_item__product_id"
            )
        )

        if consume:

            require(
                reservations
                and len(reservations)
                == sale.items.count(),
                "Existem produtos sem reserva."
            )

        for reservation in reservations:

            item = reservation.sale_item

            require(
                reservation.quantity
                == item.quantity,
                "Quantidade reservada inconsistente."
            )

            if consume:

                InventoryService.consume_reserved_stock(
                    product=item.product,
                    quantity=reservation.quantity,
                    source=StockMovement.Source.SALE,
                    user=user,
                    reason="Conclusão da venda",
                    reference=sale.code,
                )

                reservation.status = (
                    StockReservation.Status.CONSUMED
                )

            else:

                InventoryService.release_stock(
                    product=item.product,
                    quantity=reservation.quantity,
                    source=StockMovement.Source.SALE,
                    user=user,
                    reason="Cancelamento da reserva",
                    reference=sale.code,
                )

                reservation.status = (
                    StockReservation.Status.RELEASED
                )

            reservation.closed_at = timezone.now()

            reservation.save()

    @classmethod
    def consume_sale(cls, sale, user):

        cls._close(
            sale,
            user,
            consume=True,
        )

    @classmethod
    def release_sale(cls, sale, user):

        cls._close(
            sale,
            user,
            consume=False,
        )