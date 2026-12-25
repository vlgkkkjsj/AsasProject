from django import forms
from django.db.models import Q
from django.core.files.uploadedfile import UploadedFile

from .models import Product, ArtistGroup, Collection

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

        localized_fields = (
            "cost_price",
            "sale_price",
        )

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

            "sku": (
                "Deixe vazio para gerar automaticamente."
            ),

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
                    )
                }
            ),

            "cost_price": forms.TextInput(
                attrs={
                    "inputmode": "decimal",
                    "placeholder": "0,00",
                }
            ),

            "sale_price": forms.TextInput(
                attrs={
                    "inputmode": "decimal",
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

        if not self.instance.pk and not self.is_bound:
            self.initial["cost_price"] = None
            self.initial["sale_price"] = None

            self.fields["cost_price"].widget.attrs["placeholder"] = (
                "Ex.: 1,50"
            )

            self.fields["sale_price"].widget.attrs["placeholder"] = (
                "Ex.: 5,00"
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
        collection_filter = Q(is_active=True)

        if self.instance.pk and self.instance.collection_id:
        
            collection_filter |= Q(
                pk=self.instance.collection_id
            )

        self.fields["collection"].queryset = (
            Collection.objects.filter(
                collection_filter
            ).order_by("name")
        )

        for field in self.fields.values():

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

    def clean_sku(self):

        return self.cleaned_data.get(
            "sku",
            ""
        ).strip().upper()

    def clean_name(self):

        return self.cleaned_data["name"].strip()

    def clean_image(self):

        image = self.cleaned_data.get("image")

        if isinstance(image, UploadedFile):

            if image.size > 5 * 1024 * 1024:

                raise forms.ValidationError(
                    "A imagem deve possuir até 5 MB."
                )

        return image