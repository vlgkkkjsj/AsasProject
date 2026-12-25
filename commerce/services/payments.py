from django.db import transaction
from django.utils import timezone

from commerce.models import (
    Sale,
    Payment,
    ZERO,
)

from commerce.exceptions import require

from .pricing import (
    lock_sale,
    money,
    units,
)


def paid(sale):

    payments = sale.payments.exclude(
        status__in=[
            Payment.Status.PENDING,
            Payment.Status.CANCELLED,
        ]
    )

    return sum(
        (
            payment.remaining_amount
            for payment in payments
        ),
        ZERO,
    )


class PaymentService:

    @staticmethod
    def get_paid_amount(sale):

        return paid(sale)

    @staticmethod
    def get_remaining_amount(sale):

        return max(
            ZERO,
            sale.total_amount - paid(sale),
        )

    @staticmethod
    @transaction.atomic
    def register_payment(
        sale,
        user,
        method,
        amount,
        request_key,
        received_amount=None,
        fee_amount=ZERO,
        installments=1,
        transaction_reference="",
    ):

        sale = lock_sale(sale)

        amount = money(amount)

        fee_amount = money(
            fee_amount or ZERO
        )

        installments = units(
            installments
        )

        received_amount = money(
            received_amount
            if received_amount is not None
            else amount
        )

        require(
            method in Payment.Method.values,
            "Método de pagamento inválido."
        )

        require(
            request_key,
            "Identificador de pagamento ausente."
        )

        require(
            amount > ZERO,
            "O pagamento deve ser positivo."
        )

        require(
            fee_amount <= amount,
            "A taxa supera o pagamento."
        )

        require(
            received_amount >= amount,
            "Valor recebido insuficiente."
        )

        if method != Payment.Method.CASH:

            require(
                received_amount == amount,
                "Troco permitido somente em dinheiro."
            )

        if installments > 1:

            require(
                method == Payment.Method.CREDIT,
                "Parcelamento somente no crédito."
            )

        data = {
            "sale": sale,
            "received_by": user,
            "method": method,
            "amount": amount,
            "received_amount": received_amount,
            "fee_amount": fee_amount,
            "installments": installments,
            "transaction_reference": transaction_reference,
        }

        previous = (
            Payment.objects
            .filter(request_key=request_key)
            .first()
        )

        if previous:

            require(
                all(
                    getattr(previous, key) == value
                    for key, value in data.items()
                ),
                "Chave utilizada em outro pagamento."
            )

            return previous

        require(
            sale.status == Sale.Status.PENDING,
            "A venda não está aguardando pagamento."
        )

        remaining = (
            sale.total_amount - paid(sale)
        )

        require(
            amount <= remaining,
            "Pagamento superior ao saldo da venda."
        )

        payment = Payment(
            **data,
            request_key=request_key,
            change_amount=received_amount - amount,
            status=Payment.Status.CONFIRMED,
            confirmed_at=timezone.now(),
        )

        payment.full_clean()

        payment.save()

        return payment