from decimal import Decimal, InvalidOperation

from commerce.models import (
    Sale,
    ZERO,
    CENT,
)

from commerce.exceptions import (
    CommerceError,
    InvalidPriceError,
    InvalidQuantityError,
    require,
)


def money(value):

    try:

        value = Decimal(str(value))

        if not value.is_finite():

            raise InvalidPriceError(
                "Valor monetário inválido."
            )

        if value < ZERO:

            raise InvalidPriceError(
                "O valor não pode ser negativo."
            )

        if value >= Decimal("1000000000000"):

            raise InvalidPriceError(
                "Valor acima do limite permitido."
            )

        if value != value.quantize(CENT):

            raise InvalidPriceError(
                "Utilize até duas casas decimais."
            )

        return value.quantize(CENT)

    except (
        InvalidOperation,
        TypeError,
        ValueError,
    ):

        raise InvalidPriceError(
            "Informe um valor monetário válido."
        )


def units(value):

    if type(value) is not int or value <= 0:

        raise InvalidQuantityError(
            "Informe uma quantidade inteira positiva."
        )

    return value


def lock_sale(sale, *statuses):

    locked_sale = (
        Sale.objects
        .select_for_update()
        .get(pk=sale.pk)
    )

    if statuses and locked_sale.status not in statuses:

        raise CommerceError(
            "A venda não permite esta operação."
        )

    return locked_sale


class PricingService:

    @staticmethod
    def recalculate(sale, discount=ZERO):

        discount = money(discount)

        items = list(
            sale.items.order_by("pk")
        )

        bases = [
            int(
                money(
                    item.subtotal
                    - item.discount_amount
                ) * 100
            )
            for item in items
        ]

        total_cents = sum(bases)

        discount_cents = int(discount * 100)

        require(
            discount_cents <= total_cents,
            "O desconto supera o valor da venda."
        )

        portions = [
            divmod(
                base * discount_cents,
                total_cents or 1,
            )
            for base in bases
        ]

        shares = [
            portion[0]
            for portion in portions
        ]

        remaining = (
            discount_cents - sum(shares)
        )

        positions = sorted(
            range(len(items)),
            key=lambda index: -portions[index][1]
        )

        for index in positions[:remaining]:

            shares[index] += 1

        for item, base, share in zip(
            items,
            bases,
            shares,
        ):

            item.allocated_sale_discount = (
                share * CENT
            )

            item.total_amount = (
                base - share
            ) * CENT

            item.full_clean()

            item.save(
                update_fields=[
                    "allocated_sale_discount",
                    "total_amount",
                ]
            )

        sale.subtotal = money(
            sum(
                (
                    item.subtotal
                    for item in items
                ),
                ZERO,
            )
        )

        sale.total_cost = money(
            sum(
                (
                    item.total_cost
                    for item in items
                ),
                ZERO,
            )
        )

        sale.total_amount = (
            total_cents - discount_cents
        ) * CENT

        sale.discount_amount = (
            sale.subtotal - sale.total_amount
        )

        sale.full_clean()

        sale.save()

        return sale