
from django import forms

from .models import StockMovement


class BaseInventoryForm(forms.Form):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            field.widget.attrs["class"] = "form-input"


class StockMovementForm(BaseInventoryForm):

    movement_type = forms.ChoiceField(
        label="Tipo de movimentação",
        choices=[
            (
                StockMovement.MovementType.ENTRY,
                "Entrada de estoque",
            ),
            (
                StockMovement.MovementType.EXIT,
                "Saída de estoque",
            ),
        ],
    )

    quantity = forms.IntegerField(
        label="Quantidade",
        min_value=1,
        widget=forms.NumberInput(
            attrs={"placeholder": "Ex.: 10"},
        ),
    )

    reason = forms.CharField(
        label="Motivo da movimentação",
        required=True,
        max_length=1000,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Descreva o motivo...",
            },
        ),
    )

    reference = forms.CharField(
        label="Referência",
        required=False,
        max_length=150,
        widget=forms.TextInput(
            attrs={"placeholder": "Ex.: Compra 001"},
        ),
    )


class StockAdjustmentForm(BaseInventoryForm):

    new_quantity = forms.IntegerField(
        label="Nova quantidade física",
        min_value=0,
        help_text="Informe a quantidade física real do produto.",
    )

    reason = forms.CharField(
        label="Motivo do ajuste",
        required=True,
        max_length=1000,
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": "Justifique o ajuste...",
            },
        ),
    )


class StockConfigurationForm(BaseInventoryForm):

    minimum_quantity = forms.IntegerField(
        label="Estoque mínimo",
        min_value=0,
        help_text=(
            "O sistema emitirá um alerta quando a quantidade "
            "disponível atingir ou ficar abaixo desse valor."
        ),
    )

    location = forms.CharField(
        label="Localização",
        required=False,
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Ex.: Caixa 01, Prateleira A",
            },
        ),
    )
