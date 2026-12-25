from decimal import Decimal
from django import forms
from django.forms import (
    BaseInlineFormSet,
    inlineformset_factory,
    formset_factory,
    )
from catalog.models import Product
from production.models import(
    RawMaterial,
    MaterialMovement,
    BillOfMaterials,
    BillOfMaterialsItem,
)
class StyledFormMixin:
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for field in self.fields.values():
            if isinstance(
                field.widget,
                forms.CheckboxInput,
            ):
                field.widget.attrs["class"]=(
                    "form-checkbox"
                )
            elif not isinstance(
                field.widget,
                forms.HiddenInput,
            ):
                field.widget.attrs["class"] = (
                    "form-input"
                )
class BaseProductionForm(
    StyledFormMixin,
    forms.Form,
):
    pass
class BaseProductionModelForm(
    StyledFormMixin,
    forms.ModelForm,
):
    pass
class RawMaterialForm(BaseProductionModelForm):
    class Meta:
        model = RawMaterial
        fields = [
            "code",
            "name",
            "description",
            "unit",
            "minimum_quantity",
            "supplier",
            "location",
            "is_active",
        ]
        labels = {
            "code":"Código",
            "name": "Nome do material",
            "description": "Descrição",
            "unit": "Unidade de medida",
            "minimum_quantity":"Estoque mínimo",
            "supplier": "Fornecedor",
            "location":"Localização",
            "is_active": "Material ativo",
        }
        widgets = {
            "description": forms.Textarea(
                attrs={"rows":3}
            ),
        }
    def clean_code(self):
        return(
            self.cleaned_data["code"]
            .strip()
            .upper()
        )
    def clean_name(self):
        return self.cleaned_data["name"].strip()

class MaterialMovementForm(BaseProductionForm):

    MOVEMENT_CHOICES = [
        (
            MaterialMovement.MovementType.ENTRY,
            "Entrada de material",
        ),
        (
            MaterialMovement.MovementType.EXIT,
            "Saída de material",
        ),
        (
            MaterialMovement.MovementType.LOSS,
            "Registro de perda",
        ),
    ]

    movement_type = forms.ChoiceField(
        label="Tipo de movimentação",
        choices=MOVEMENT_CHOICES,
    )

    quantity = forms.DecimalField(
        label="Quantidade",
        max_digits=14,
        decimal_places=4,
        min_value=Decimal("0.0001"),
    )

    unit_cost = forms.DecimalField(
        label="Custo unitário",
        max_digits=14,
        decimal_places=6,
        min_value=Decimal("0"),
        required=False,
        help_text=(
            "Informe o custo de aquisição "
            "nas entradas de materiais."
        ),
    )

    reason = forms.CharField(
        label="Motivo",
        max_length=1000,
        widget=forms.Textarea(
            attrs={"rows": 3}
        ),
    )

    reference = forms.CharField(
        label="Referência",
        max_length=150,
        required=False,
    )

    def clean(self):

        cleaned_data = super().clean()

        movement_type = cleaned_data.get(
            "movement_type"
        )

        unit_cost = cleaned_data.get(
            "unit_cost"
        )

        if (
            movement_type
            == MaterialMovement.MovementType.ENTRY
            and unit_cost is None
        ):

            self.add_error(
                "unit_cost",
                "Informe o custo unitário da entrada.",
            )

        return cleaned_data

class MaterialAdjustmentForm(BaseProductionForm):
     new_quantity = forms.DecimalField(
         label = "Nova quantidade em estoque",
         max_digits=14,
         decimal_places=4,
         min_value=Decimal("0"),
     )
     reason = forms.CharField(
         label="Motivo do ajuste",
         max_length=1000,
         widget=forms.Textarea(
             attrs={"rows":3}
         ),
     )
     reference = forms.CharField(
         label="Referência",
         max_length=150,
         required=False
     )
class BillOfMaterialsForm(
    BaseProductionModelForm
):
    class Meta:
        model = BillOfMaterials

        fields = [
            "product",
            "name",
            "instructions",
            "estimated_minutes",
            "labor_cost",
            "overhead_cost",
            "is_active"
        ]
        labels = {
            "product": "Produto",
            "name": "Nome da ficha técnica",
            "instructions": "Instruções de fabricação",
            "estimated_minutes": "Minutos por unidade",
            "labor_cost":"Mão de obra por unidade",
            "overhead_cost": "Custo indireto por unidade",
            "is_active": "Ficha técnica ativa",
        }
        widgets = {
            "instructions": forms.Textarea(
                attrs={"rows":4}
            ),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        products = Product.objects.filter(
            status=Product.Status.ACTIVE
        )   
        if self.instance.pk:
            products = products | Product.objects.filter(
                pk = self.instance.product_id
            )
            self.fields["product"].disabled = True
        else:
            products = products.filter(
                bill_of_materials__isnull=True            )
        self.fields["product"].queryset=(
            products.distinct().order_by("name")
        )
class BillOfMaterialsItemForm(BaseProductionModelForm):
    class Meta:
        model = BillOfMaterialsItem
        fields = [
            "material",
            "quantity",
            "waste_percentage"
        ]
        labels = {
            "material": "Matéria-prima",
            "quantity": "Quantidade por unidade",
            "waste_percentage": "Desperdício(%)",
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        materials = RawMaterial.objects.filter(
            is_active=True
        )
        if self.instance.pk:
            materials = (
                materials
                | RawMaterial.objects.filter(
                    pk=self.instance.material_id
                )
            )
        self.fields["material"].queryset = (
            materials.distinct().order_by("name")
        )
class BaseBillOfMaterialsItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()

        if any(self.errors):
            return
        materials = set()

        for form in self.forms:
            data = form.cleaned_data
            if not data :
                continue
            if data.get("DELETE"):
                continue
            material = data.get("material")

            if material is None:
                continue
            if not material.is_active:
                raise forms.ValidationError(
                    "Não utilize materiais inativos."
                )
            if material.pk in materials:
                raise forms.ValidationError(
                    "Não repita matérias-primas "
                    "na mesma ficha técnica."
                )
            materials.add(material.pk)
        if not materials:
            raise forms.ValidationError(
                "Adicione pelo menos um componente"
            )
BillOfMaterialsItemFormSet = inlineformset_factory(
    BillOfMaterials,
    BillOfMaterialsItem,
    form=BillOfMaterialsItemForm,
    formset=BaseBillOfMaterialsItemFormSet,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
    max_num=100,
    validate_max=True,
)
class ProductionOrderForm(BaseProductionForm):
    product = forms.ModelChoiceField(
        label="Produto",
        queryset = Product.objects.none(),
    ) 
    quantity=forms.IntegerField(
        label = "Quantidade planejada",
        min_value=1,
        max_value=2147483647,
    )
    planned_date = forms.DateField(
        label="Data planejada",
        required=False,
        widget=forms.DateInput(
            attrs={"type": "date"}
        ),
    )
    notes = forms.CharField(
        label="Observações",
        required=False,
        max_length=2000,
        widget=forms.Textarea(
            attrs={"rows": 4}
        ),
    )
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["product"].queryset = (
            Product.objects.filter(
                status = Product.Status.ACTIVE,
                bill_of_materials__is_active=True,
            ).order_by("name")
        )
class ProductionCompletionForm(BaseProductionForm):
    produced_quantity = forms.IntegerField(
        label="Quantidade aprovada",
        min_value=0,
    )
    rejected_quantity = forms.IntegerField(
        label = "Quantidade rejeitada",
        min_value=0,
        initial=0,
    )
    labor_cost = forms.DecimalField(
        label="Custo real de mão de obra",
        max_digits=14,
        decimal_places=6,
        min_value=Decimal("0"),
        required=False
    )
    overhead_cost = forms.DecimalField(
        label="Custos indiretos reais",
        max_digits=14,
        decimal_places=6,
        min_value=Decimal("0"),
        required=False,
    )
    def __init__(self, *args,order,**kwargs):
        self.order = order

        super().__init__(*args, **kwargs)

        self.fields["produced_quantity"].initial=(
            order.planned_quantity
        )
    def clean(self):
        cleaned_data = super().clean()
        produced = cleaned_data.get(
            "produced_quantity"
        )
        rejected = cleaned_data.get(
            "rejected_quantity"
        )
        if produced is None or rejected is None:
            return cleaned_data
        total = produced + rejected

        if total <=0:
            raise forms.ValidationError(
                "Informe a quantidade fabricada. "
            )
        if total > self.order.planned_quantity:
            raise forms.ValidationError(
                "A quantidade ultrapassa o planejamento."
            )
        return cleaned_data

class ProductionConsumptionForm(BaseProductionForm):
    material_id = forms.IntegerField(
        min_value=1,
        widget=forms.HiddenInput(),
    )
    consumed_quantity = forms.DecimalField(
        label = "Quantidade consumida",
        max_digits=14,
        decimal_places=4,
        min_value=Decimal("0"),
    )
    waste_quantity = forms.DecimalField(
        label = "Quantidade desperdiçada",
        max_digits=14,
        decimal_places=4,
        min_value=Decimal("0"),
        initial=Decimal("0"),
    )
    def clean(self):
        cleaned_data = super().clean()
        consumed = cleaned_data.get(
            "consumed_quantity"
        )
        waste = cleaned_data.get(
            "waste_quantity"
        )
        if consumed is None or waste is None:
            return cleaned_data
        if waste > consumed:
            self.add_error(
                "waste_quantity",
                "Aperda não pode superar o consumo.",
            )
        return cleaned_data
ProductionConsumptionFormSet = formset_factory(
    ProductionConsumptionForm,
    extra=0,
    max_num=100,
    validate_max=True,
)
class ProductionCancellationForm(BaseProductionForm):
    reason = forms.CharField(
        label="Motivo do cancelamento",
        max_length=1000,
        widget=forms.Textarea(
            attrs={"rows":4}
        ),
    )