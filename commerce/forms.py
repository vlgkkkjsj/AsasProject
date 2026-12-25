from decimal import Decimal
from uuid import uuid4

from django import forms

from catalog.models import Product

from .models import (
    Sale,
    Payment,
)


class BaseCommerceForm(forms.Form):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            if isinstance(
                field.widget,
                forms.HiddenInput
            ):
                continue

            if isinstance(
                field.widget,
                forms.CheckboxInput
            ):

                field.widget.attrs["class"] = (
                    "form-checkbox"
                )

            else:

                field.widget.attrs["class"] = (
                    "form-input"
                )


class RequestForm(BaseCommerceForm):

    request_key = forms.UUIDField(
        initial=uuid4,
        widget=forms.HiddenInput(),
    )


class SaleForm(RequestForm):

    channel = forms.ChoiceField(
        label="Canal de venda",
        choices=[
            choice
            for choice in Sale.Channel.choices
            if choice[0] != Sale.Channel.ORDER
        ],
    )

    notes = forms.CharField(
        label="Observações",
        required=False,
        widget=forms.Textarea(
            attrs={"rows": 3}
        ),
    )


class CartItemForm(BaseCommerceForm):

    product = forms.ModelChoiceField(
        label="Produto",
        queryset=Product.objects.filter(
            status="active"
        ).order_by("name"),
    )

    quantity = forms.IntegerField(
        label="Quantidade",
        min_value=1,
        initial=1,
    )

    discount = forms.DecimalField(
        label="Desconto do item (R$)",
        decimal_places=2,
        max_digits=14,
        min_value=Decimal("0.00"),
        initial=Decimal("0.00"),
    )


class PrepareSaleForm(BaseCommerceForm):

    discount = forms.DecimalField(
        label="Desconto adicional (R$)",
        decimal_places=2,
        max_digits=14,
        min_value=Decimal("0.00"),
        initial=Decimal("0.00"),
    )


class PaymentForm(RequestForm):

    method = forms.ChoiceField(
        label="Forma de pagamento",
        choices=Payment.Method.choices,
    )

    amount = forms.DecimalField(
        label="Valor do pagamento",
        decimal_places=2,
        max_digits=14,
        min_value=Decimal("0.01"),
    )

    received_amount = forms.DecimalField(
        label="Valor recebido em dinheiro",
        decimal_places=2,
        max_digits=14,
        min_value=Decimal("0.00"),
        required=False,
    )

    fee_amount = forms.DecimalField(
        label="Taxa da operadora",
        decimal_places=2,
        max_digits=14,
        min_value=Decimal("0.00"),
        initial=Decimal("0.00"),
        required=False,
    )

    installments = forms.IntegerField(
        label="Parcelas",
        initial=1,
        min_value=1,
    )

    transaction_reference = forms.CharField(
        label="Referência da transação",
        max_length=150,
        required=False,
    )


class OrderForm(RequestForm):

    customer_name = forms.CharField(
        label="Nome para retirada",
        max_length=150,
    )

    customer_phone = forms.CharField(
        label="WhatsApp",
        max_length=30,
        required=False,
        widget=forms.TextInput(
            attrs={"inputmode": "tel"}
        ),
    )

    customer_instagram = forms.CharField(
        label="Instagram",
        max_length=100,
        required=False,
    )

    delivery_date = forms.DateField(
        label="Previsão de entrega",
        required=False,
        widget=forms.DateInput(
            attrs={"type": "date"},
            format="%Y-%m-%d",
        ),
    )

    delivery_location = forms.CharField(
        label="Local de entrega",
        max_length=255,
        required=False,
    )

    customization = forms.CharField(
        label="Personalização",
        required=False,
        widget=forms.Textarea(
            attrs={"rows": 4}
        ),
    )

    notes = forms.CharField(
        label="Observações",
        required=False,
        widget=forms.Textarea(
            attrs={"rows": 3}
        ),
    )


class CancellationForm(RequestForm):

    reason = forms.CharField(
        label="Motivo do cancelamento",
        widget=forms.Textarea(
            attrs={"rows": 3}
        ),
    )


class RefundForm(RequestForm):

    item_id = forms.IntegerField(
        min_value=1,
        widget=forms.HiddenInput(),
    )

    quantity = forms.IntegerField(
        label="Quantidade devolvida",
        min_value=1,
        initial=1,
    )

    reason = forms.CharField(
        label="Motivo da devolução",
    )

    return_to_stock = forms.BooleanField(
        label="Devolver ao estoque",
        initial=True,
        required=False,
    )