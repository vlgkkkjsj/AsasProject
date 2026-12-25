
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from catalog.models import Product


class RawMaterial(models.Model):

    class Unit(models.TextChoices):

        UNIT = "unit", "Unidade"
        SHEET = "sheet", "Folha"
        METER = "meter", "Metro"
        CENTIMETER = "cm", "Centímetro"
        GRAM = "gram", "Grama"
        KILOGRAM = "kg", "Quilograma"
        MILLILITER = "ml", "Mililitro"
        LITER = "liter", "Litro"

    code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Código",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="Nome",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Descrição",
    )

    unit = models.CharField(
        max_length=20,
        choices=Unit.choices,
        default=Unit.UNIT,
        verbose_name="Unidade de medida",
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name="Quantidade em estoque",
    )

    minimum_quantity = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name="Estoque mínimo",
    )

    unit_cost = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name="Custo por unidade de medida",
    )

    supplier = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Fornecedor",
    )

    location = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Localização",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativo",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = ["name"]

        verbose_name = "Matéria-prima"

        verbose_name_plural = "Matérias-primas"

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=0),
                name="material_quantity_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(unit_cost__gte=0),
                name="material_cost_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(minimum_quantity__gte=0),
                name="material_minimum_non_negative",
            ),
        ]

    @property
    def total_value(self):

        return self.quantity * self.unit_cost

    @property
    def is_low_stock(self):

        return self.quantity <= self.minimum_quantity

    @property
    def is_out_of_stock(self):

        return self.quantity == 0

    def __str__(self):

        return f"{self.code} - {self.name}"


class MaterialMovement(models.Model):

    class MovementType(models.TextChoices):

        ENTRY = "entry", "Entrada"
        EXIT = "exit", "Saída"
        ADJUSTMENT = "adjustment", "Ajuste"
        CONSUMPTION = "consumption", "Consumo"
        LOSS = "loss", "Perda"
        RETURN = "return", "Devolução"

    material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="movements",
        verbose_name="Matéria-prima",
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices,
        verbose_name="Tipo de movimentação",
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        verbose_name="Quantidade",
    )

    quantity_before = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        verbose_name="Quantidade anterior",
    )

    quantity_after = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        verbose_name="Quantidade posterior",
    )

    unit_cost = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=Decimal("0"),
        verbose_name="Custo unitário da movimentação",
    )

    reason = models.TextField(
        blank=True,
        verbose_name="Motivo",
    )

    reference = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Referência",
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="material_movements",
        verbose_name="Responsável",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:

        ordering = ["-created_at", "-pk"]

        verbose_name = "Movimentação de material"

        verbose_name_plural = "Movimentações de materiais"

        indexes = [
            models.Index(
                fields=["material", "-created_at"],
            ),
            models.Index(
                fields=["movement_type", "created_at"],
            ),
            models.Index(
                fields=["reference"],
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="material_movement_positive",
            ),
            models.CheckConstraint(
                condition=Q(quantity_before__gte=0),
                name="material_before_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(quantity_after__gte=0),
                name="material_after_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(unit_cost__gte=0),
                name="material_movement_cost_valid",
            ),
        ]

    @property
    def total_cost(self):

        return self.quantity * self.unit_cost

    def __str__(self):

        return (
            f"{self.material.name} | "
            f"{self.get_movement_type_display()} | "
            f"{self.quantity}"
        )
class BillOfMaterials(models.Model):

    product = models.OneToOneField(
        Product,
        on_delete=models.PROTECT,
        related_name="bill_of_materials",
        verbose_name="Produto",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="Nome da ficha técnica",
    )

    instructions = models.TextField(
        blank=True,
        verbose_name="Instruções de fabricação",
    )

    estimated_minutes = models.PositiveIntegerField(
        default=0,
        verbose_name="Tempo estimado por unidade",
    )

    labor_cost = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name="Mão de obra por unidade",
    )

    overhead_cost = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name="Custos indiretos por unidade",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["product__name"]
        verbose_name = "Ficha técnica"
        verbose_name_plural = "Fichas técnicas"

        constraints = [
            models.CheckConstraint(
                condition=Q(labor_cost__gte=0),
                name="bom_labor_cost_valid",
            ),
            models.CheckConstraint(
                condition=Q(overhead_cost__gte=0),
                name="bom_overhead_cost_valid",
            ),
        ]

    @property
    def material_cost(self):
        return sum(
            (
                item.total_cost
                for item in self.items.select_related("material")
            ),
            Decimal("0"),
        )

    @property
    def total_unit_cost(self):
        return (
            self.material_cost
            + self.labor_cost
            + self.overhead_cost
        )

    def __str__(self):
        return f"{self.product.name} - {self.name}"

class BillOfMaterialsItem(models.Model):

    bill_of_materials = models.ForeignKey(
        BillOfMaterials,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Ficha técnica",
    )

    material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="bill_of_materials_items",
        verbose_name="Matéria-prima",
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
        verbose_name="Quantidade por produto",
    )

    waste_percentage = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name="Percentual adicional de perda",
    )

    class Meta:
        ordering = ["material__name"]
        verbose_name = "Componente da ficha técnica"
        verbose_name_plural = "Componentes da ficha técnica"

        constraints = [
            models.UniqueConstraint(
                fields=["bill_of_materials", "material"],
                name="unique_material_per_bom",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="bom_item_quantity_positive",
            ),
            models.CheckConstraint(
                condition=Q(waste_percentage__gte=0),
                name="bom_item_waste_valid",
            ),
        ]

    @property
    def required_quantity(self):
        return self.quantity * (
            Decimal("1")
            + self.waste_percentage / Decimal("100")
        )

    @property
    def total_cost(self):
        return self.required_quantity * self.material.unit_cost

    def __str__(self):
        return (
            f"{self.material.name} - "
            f"{self.quantity} "
            f"{self.material.get_unit_display()}"
        )


class ProductionOrder(models.Model):

    class Status(models.TextChoices):
        DRAFT = "draft", "Rascunho"
        PLANNED = "planned", "Planejada"
        IN_PROGRESS = "in_progress", "Em produção"
        COMPLETED = "completed", "Concluída"
        CANCELLED = "cancelled", "Cancelada"

    code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Código da ordem",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="production_orders",
        verbose_name="Produto",
    )

    bill_of_materials = models.ForeignKey(
        BillOfMaterials,
        on_delete=models.PROTECT,
        related_name="production_orders",
        verbose_name="Ficha técnica",
    )

    planned_quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Quantidade planejada",
    )

    produced_quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantidade produzida",
    )

    rejected_quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantidade rejeitada",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name="Situação",
    )

    estimated_cost = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        default=Decimal("0"),
        verbose_name="Custo estimado",
    )

    actual_material_cost = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        default=Decimal("0"),
        verbose_name="Custo real dos materiais",
    )

    actual_labor_cost = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        default=Decimal("0"),
        verbose_name="Custo real da mão de obra",
    )

    actual_overhead_cost = models.DecimalField(
        max_digits=16,
        decimal_places=4,
        default=Decimal("0"),
        verbose_name="Custos indiretos reais",
    )

    notes = models.TextField(
        blank=True,
        verbose_name="Observações",
    )

    planned_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Data planejada",
    )

    started_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Início da produção",
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Conclusão da produção",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_production_orders",
        verbose_name="Criado por",
    )

    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_production_orders",
        verbose_name="Concluído por",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "Ordem de produção"
        verbose_name_plural = "Ordens de produção"

        indexes = [
            models.Index(
                fields=["status", "created_at"],
            ),
            models.Index(
                fields=["product", "created_at"],
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(planned_quantity__gt=0),
                name="production_planned_positive",
            ),
            models.CheckConstraint(
                condition=Q(
                    produced_quantity__lte=F("planned_quantity")
                    - F("rejected_quantity")
                ),
                name="production_output_within_plan",
            ),
            models.CheckConstraint(
                condition=Q(
                    estimated_cost__gte=0,
                    actual_material_cost__gte=0,
                    actual_labor_cost__gte=0,
                    actual_overhead_cost__gte=0,
                ),
                name="production_costs_non_negative",
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.bill_of_materials_id and self.product_id:
            if self.bill_of_materials.product_id != self.product_id:
                raise ValidationError({
                    "bill_of_materials": (
                        "A ficha técnica não pertence ao produto."
                    ),
                })

    @property
    def total_actual_cost(self):
        return (
            self.actual_material_cost
            + self.actual_labor_cost
            + self.actual_overhead_cost
        )

    @property
    def actual_unit_cost(self):
        if self.produced_quantity == 0:
            return Decimal("0")

        return self.total_actual_cost / self.produced_quantity

    @property
    def production_efficiency(self):
        if self.planned_quantity == 0:
            return Decimal("0")

        return (
            Decimal(self.produced_quantity)
            / Decimal(self.planned_quantity)
            * Decimal("100")
        )

    @property
    def cost_variance(self):
        return self.total_actual_cost - self.estimated_cost

    def __str__(self):
        return f"{self.code} - {self.product.name}"

class ProductionConsumption(models.Model):
        production_order = models.ForeignKey(
            ProductionOrder,
            on_delete=models.PROTECT,
            related_name="consumptions",
            verbose_name="Ordem de produção",
        )
        material = models.ForeignKey(
            RawMaterial,
            on_delete=models.PROTECT,
            related_name="production_consumptions",
            verbose_name = "Matéria-prima",
        )
        planned_quantity = models.DecimalField(
            max_digits=14,
            decimal_places=4,
            verbose_name="Consumo planejado",
        )
        consumed_quantity = models.DecimalField(
            max_digits=14,
            decimal_places=4,
            default=Decimal("0"),
            verbose_name="Consumo real",
        )
        waste_quantity = models.DecimalField(
            max_digits=14,
            decimal_places=4,
            default=Decimal("0"),
            verbose_name="Perda de material",
        )
        unit_cost = models.DecimalField(
            max_digits=14,
            decimal_places=6,
            verbose_name="Custo unitário registrado"
        )
        created_at = models.DateTimeField(
            auto_now_add=True,
        )
        class Meta:
            verbose_name = "Consumo de produção"
            verbose_name_plural = "Consumos de produção"
            constraints = [
                models.UniqueConstraint(
                    fields=["production_order","material"],
                    name="unique_material_per_production",
                ),
                models.CheckConstraint(
                    condition=Q(
                        planned_quantity__gte=0,
                        consumed_quantity__gte=0,
                        waste_quantity__gte=0,
                        unit_cost__gte=0,
                    ),
                    name="production_consumption_valid",
                ),
                models.CheckConstraint(
                    condition=Q(
                        waste_quantity__lte=F("consumed_quantity")
                    ),
                    name="production_waste_within_consumption",
                ),
            ]
        @property
        def total_cost(self):
            return(
                self.consumed_quantity*self.unit_cost
            )
        @property
        def waste_cost(self):
            return(
                self.waste_quantity*self.unit_cost
            )
        @property
        def quantity_variance(self):
            return(
                self.consumed_quantity-self.planned_quantity
            )
        def __str__(self):
            return (
                f"{self.production_order.code}- "
                f"{self.material.name}"
            )