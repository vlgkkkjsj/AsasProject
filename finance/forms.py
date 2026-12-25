from decimal import Decimal
from uuid import uuid4

from django import forms

from commerce.forms import BaseCommerceForm

from .models import Expense


class ExpenseForm(BaseCommerceForm):

    request_key = forms.UUIDField(
        initial=uuid4,
        widget=forms.HiddenInput(),
    )

    description = forms.CharField(
        label="Descrição da despesa",
        max_length=160,
    )

    category = forms.ChoiceField(
        label="Categoria",
        choices=Expense.Category.choices,
    )

    amount = forms.DecimalField(
        label="Valor (R$)",
        max_digits=14,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )

    due_date = forms.DateField(
        label="Vencimento",
        required=False,
        widget=forms.DateInput(
            attrs={"type": "date"},
            format="%Y-%m-%d",
        ),
    )

    notes = forms.CharField(
        label="Observações",
        required=False,
        widget=forms.Textarea(
            attrs={"rows": 3}
        ),
    )


class ExpenseCancellationForm(BaseCommerceForm):

    reason = forms.CharField(
        label="Motivo do cancelamento",
        max_length=255,
    )


class FinanceFilterForm(BaseCommerceForm):

    start = forms.DateField(
        label="Data inicial",
        required=False,
        widget=forms.DateInput(
            attrs={"type": "date"},
            format="%Y-%m-%d",
        ),
    )

    end = forms.DateField(
        label="Data final",
        required=False,
        widget=forms.DateInput(
            attrs={"type": "date"},
            format="%Y-%m-%d",
        ),
    )

    def clean(self):

        cleaned = super().clean()

        start = cleaned.get("start")

        end = cleaned.get("end")

        if start and end and start > end:

            raise forms.ValidationError(
                "A data inicial supera a data final."
            )

        return cleaned