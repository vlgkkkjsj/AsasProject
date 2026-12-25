from django.db import transaction

from commerce.models import (
    Sale,
    SaleItem,
    ZERO,
)

from commerce.exceptions import require

from .pricing import (
    PricingService,
    lock_sale,
    money,
    units,
)


class CartService:

    @staticmethod
    @transaction.atomic
    def create_sale(
        user,
        channel=Sale.Channel.POS,
        notes="",
        request_key=None,
    ):

        require(
            channel in Sale.Channel.values,
            "Canal de venda inválido."
        )

        data = {
            "operator": user,
            "channel": channel,
            "notes": notes,
        }

        if request_key is None:

            return Sale.objects.create(
                **data
            )

        sale, created = (
            Sale.objects.get_or_create(
                idempotency_key=request_key,
                defaults=data,
            )
        )

        require(
            sale.operator_id == user.pk
            and sale.channel == channel
            and sale.notes == notes,
            "Identificador utilizado em outra venda."
        )

        return sale

    @staticmethod
    @transaction.atomic
    def add_item(
        sale,
        product,
        quantity,
        discount=ZERO,
    ):

        sale = lock_sale(
            sale,
            Sale.Status.DRAFT,
        )

        quantity = units(quantity)

        discount = money(discount)

        require(
            product.status == "active",
            "O produto está inativo."
        )

        item = (
            SaleItem.objects
            .filter(
                sale=sale,
                product=product,
            )
            .first()
        )

        if item is None:

            item = SaleItem(
                sale=sale,
                product=product,
                product_name=product.name,
                product_sku=product.sku,
                unit_price=money(product.sale_price),
                unit_cost=money(
                    product.cost_price or ZERO
                ),
                quantity=0,
            )

        require(
            discount <= item.unit_price * quantity,
            "Desconto superior ao valor dos itens."
        )

        item.quantity += quantity

        item.subtotal = money(
            item.quantity * item.unit_price
        )

        item.discount_amount += discount

        item.total_amount = (
            item.subtotal - item.discount_amount
        )

        item.full_clean()

        item.save()

        return PricingService.recalculate(
            sale
        )

    @staticmethod
    @transaction.atomic
    def remove_item(sale, item_id):

        sale = lock_sale(
            sale,
            Sale.Status.DRAFT,
        )

        deleted, _ = (
            sale.items
            .filter(pk=item_id)
            .delete()
        )

        require(
            deleted > 0,
            "Item não encontrado."
        )

        return PricingService.recalculate(
            sale
        )

    @staticmethod
    @transaction.atomic
    def clear_cart(sale):

        sale = lock_sale(
            sale,
            Sale.Status.DRAFT,
        )

        sale.items.all().delete()

        return PricingService.recalculate(
            sale
        )