from django import forms

from .models import Product
from django.db.models import Q

from .models import Product, ArtistGroup

class ProductForm(forms.ModelForm):

    class Meta:

        model = Product

        fields = [
            "sku",
            "name",
            "description",
            "category",
            "group",
            "idol",
            "collection",
            "production_type",
            "cost_price",
            "sale_price",
            "image",
            "made_to_order",
            "status",
        ]

        labels = {
            "sku": "Código do produto (SKU)",
            "name": "Nome do produto",
            "description": "Descrição",
            "category": "Categoria",
            "group": "Grupo musical",
            "idol": "Idol",
            "collection": "Coleção",
            "production_type": "Tipo de produção",
            "cost_price": "Custo unitário (R$)",
            "sale_price": "Preço de venda (R$)",
            "image": "Fotografia",
            "made_to_order": "Disponível sob encomenda",
            "status": "Situação",
        }

        help_texts = {
            "cost_price": (
                "Valor gasto para produzir ou adquirir "
                "uma unidade do produto."
            ),

            "sale_price": (
                "Valor cobrado do cliente por unidade."
            ),

            "made_to_order": (
                "Marque caso o produto possa ser "
                "confeccionado sob encomenda."
            ),

            "image": (
                "Selecione uma fotografia de até 5 MB."
            ),
        }

        widgets = {

            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": (
                        "Descreva as características "
                        "do produto..."
                    ),
                }
            ),

            "cost_price": forms.NumberInput(
                attrs={
                    "step": "0.01",
                    "min": "0",
                    "placeholder": "0,00",
                }
            ),

            "sale_price": forms.NumberInput(
                attrs={
                    "step": "0.01",
                    "min": "0",
                    "placeholder": "0,00",
                }
            ),

            "image": forms.ClearableFileInput(
                attrs={
                    "accept": "image/*",
                }
            ),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["sku"].required = False

        self.fields["sku"].help_text = (
            "Deixe vazio para gerar automaticamente."
        )

        self.fields["name"].widget.attrs.update({
            "placeholder": "Ex.: Photocard personalizado",
        })

        self.fields["category"].empty_label = (
            "Selecione uma categoria"
        )

        self.fields["group"].empty_label = (
            "Selecione um grupo"
        )

        self.fields["idol"].empty_label = (
            "Selecione um idol"
        )

        self.fields["collection"].empty_label = (
            "Selecione uma coleção"
        )
        group_filter = Q(is_active=True)
        
        if self.instance.pk and self.instance.group_id:
        
            group_filter |= Q(
                pk=self.instance.group_id
            )
        
        self.fields["group"].queryset = (
            ArtistGroup.objects.filter(
                group_filter
            ).order_by("name")
        )

        for field in self.fields.values():

            if isinstance(
                field.widget,
                forms.CheckboxInput,
            ):

                field.widget.attrs["class"] = (
                    "form-checkbox"
                )

            else:

                field.widget.attrs["class"] = (
                    "form-input"
                )

    def clean_sku(self):

        sku = self.cleaned_data.get("sku", "")

        return sku.strip().upper()

    def clean_name(self):

        return self.cleaned_data["name"].strip()

    def clean_image(self):

        image = self.cleaned_data.get("image")

        if image and image.size > 5 * 1024 * 1024:

            raise forms.ValidationError(
                "A imagem deve possuir até 5 MB."
            )

        return image