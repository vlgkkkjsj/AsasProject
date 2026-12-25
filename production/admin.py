
from django.contrib import admin

from production.models import (
    RawMaterial,
    MaterialMovement,
    BillOfMaterials,
    BillOfMaterialsItem,
    ProductionOrder,
    ProductionConsumption,
)


class ReadOnlyAdmin(admin.ModelAdmin):

    actions = None

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False

    def has_delete_permission(self, request, obj=None):

        return False


@admin.register(RawMaterial)
class RawMaterialAdmin(admin.ModelAdmin):

    list_display = (
        "code",
        "name",
        "unit",
        "quantity",
        "minimum_quantity",
        "unit_cost",
        "display_total_value",
        "display_status",
        "is_active",
    )

    list_filter = (
        "unit",
        "is_active",
    )

    search_fields = (
        "code",
        "name",
        "supplier",
        "location",
    )

    readonly_fields = (
        "quantity",
        "unit_cost",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Identificação",
            {
                "fields": (
                    "code",
                    "name",
                    "description",
                    "unit",
                    "is_active",
                )
            },
        ),
        (
            "Estoque e custos",
            {
                "fields": (
                    "quantity",
                    "minimum_quantity",
                    "unit_cost",
                )
            },
        ),
        (
            "Fornecedor e localização",
            {
                "fields": (
                    "supplier",
                    "location",
                )
            },
        ),
        (
            "Auditoria",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    @admin.display(description="Valor em estoque")
    def display_total_value(self, obj):

        return f"R$ {obj.total_value:.2f}"

    @admin.display(description="Situação")
    def display_status(self, obj):

        if obj.is_out_of_stock:

            return "Sem estoque"

        if obj.is_low_stock:

            return "Estoque baixo"

        return "Disponível"

    def has_delete_permission(self, request, obj=None):

        return False


@admin.register(MaterialMovement)
class MaterialMovementAdmin(ReadOnlyAdmin):

    list_display = (
        "material",
        "movement_type",
        "quantity",
        "quantity_before",
        "quantity_after",
        "unit_cost",
        "performed_by",
        "created_at",
    )

    list_filter = (
        "movement_type",
        "created_at",
    )

    search_fields = (
        "material__name",
        "material__code",
        "reference",
        "reason",
    )

    list_select_related = (
        "material",
        "performed_by",
    )

    date_hierarchy = "created_at"


class BillOfMaterialsItemInline(admin.TabularInline):

    model = BillOfMaterialsItem

    extra = 1

    autocomplete_fields = (
        "material",
    )

    fields = (
        "material",
        "quantity",
        "waste_percentage",
        "display_required_quantity",
        "display_total_cost",
    )

    readonly_fields = (
        "display_required_quantity",
        "display_total_cost",
    )

    @admin.display(description="Quantidade necessária")
    def display_required_quantity(self, obj):

        if not obj or not obj.pk:

            return "-"

        return obj.required_quantity

    @admin.display(description="Custo")
    def display_total_cost(self, obj):

        if not obj or not obj.pk:

            return "-"

        return f"R$ {obj.total_cost:.4f}"


@admin.register(BillOfMaterials)
class BillOfMaterialsAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "product",
        "estimated_minutes",
        "display_material_cost",
        "labor_cost",
        "overhead_cost",
        "display_total_cost",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name",
        "product__name",
        "product__sku",
    )

    autocomplete_fields = (
        "product",
    )

    list_select_related = (
        "product",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    inlines = [
        BillOfMaterialsItemInline,
    ]

    @admin.display(description="Custo dos materiais")
    def display_material_cost(self, obj):

        return f"R$ {obj.material_cost:.4f}"

    @admin.display(description="Custo unitário total")
    def display_total_cost(self, obj):

        return f"R$ {obj.total_unit_cost:.4f}"

    def has_delete_permission(self, request, obj=None):

        return False


@admin.register(BillOfMaterialsItem)
class BillOfMaterialsItemAdmin(ReadOnlyAdmin):

    list_display = (
        "bill_of_materials",
        "material",
        "quantity",
        "waste_percentage",
        "required_quantity",
        "total_cost",
    )

    search_fields = (
        "bill_of_materials__name",
        "material__name",
    )

    list_select_related = (
        "bill_of_materials",
        "material",
    )


class ProductionConsumptionInline(admin.TabularInline):

    model = ProductionConsumption

    extra = 0

    can_delete = False

    fields = (
        "material",
        "planned_quantity",
        "consumed_quantity",
        "waste_quantity",
        "unit_cost",
        "total_cost",
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):

        return False

    def has_change_permission(self, request, obj=None):

        return False


@admin.register(ProductionOrder)
class ProductionOrderAdmin(ReadOnlyAdmin):

    list_display = (
        "code",
        "product",
        "status",
        "planned_quantity",
        "produced_quantity",
        "rejected_quantity",
        "estimated_cost",
        "display_actual_cost",
        "display_efficiency",
        "planned_date",
        "created_at",
    )

    list_filter = (
        "status",
        "planned_date",
        "created_at",
    )

    search_fields = (
        "code",
        "product__name",
        "product__sku",
        "notes",
    )

    list_select_related = (
        "product",
        "bill_of_materials",
        "created_by",
        "completed_by",
    )

    date_hierarchy = "created_at"

    inlines = [
        ProductionConsumptionInline,
    ]

    @admin.display(description="Custo real")
    def display_actual_cost(self, obj):

        return f"R$ {obj.total_actual_cost:.2f}"

    @admin.display(description="Eficiência")
    def display_efficiency(self, obj):

        return f"{obj.production_efficiency:.2f}%"


@admin.register(ProductionConsumption)
class ProductionConsumptionAdmin(ReadOnlyAdmin):

    list_display = (
        "production_order",
        "material",
        "planned_quantity",
        "consumed_quantity",
        "waste_quantity",
        "unit_cost",
        "total_cost",
        "created_at",
    )

    search_fields = (
        "production_order__code",
        "material__name",
        "material__code",
    )

    list_select_related = (
        "production_order",
        "material",
    )
    