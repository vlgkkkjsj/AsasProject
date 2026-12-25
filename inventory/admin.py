
from django.contrib import admin

from .models import Stock, StockMovement


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):

    list_display = (
        "product",
        "quantity",
        "reserved_quantity",
        "display_available",
        "minimum_quantity",
        "display_status",
        "location",
        "updated_at",
    )

    search_fields = (
        "product__name",
        "product__sku",
        "location",
    )

    list_filter = (
        "product__category",
        "product__status",
    )

    list_select_related = (
        "product",
        "product__category",
    )

    readonly_fields = (
        "product",
        "quantity",
        "reserved_quantity",
        "minimum_quantity",
        "location",
        "display_available",
        "display_status",
        "created_at",
        "updated_at",
    )

    fieldsets = (

        (
            "Identificação",
            {
                "fields": (
                    "product",
                    "location",
                ),
            },
        ),

        (
            "Quantidades",
            {
                "fields": (
                    "quantity",
                    "reserved_quantity",
                    "display_available",
                    "minimum_quantity",
                    "display_status",
                ),
            },
        ),

        (
            "Auditoria",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
            },
        ),

    )

    list_per_page = 25

    @admin.display(description="Disponível")
    def display_available(self, obj):

        return obj.available_quantity

    @admin.display(description="Situação")
    def display_status(self, obj):

        statuses = {
            "available": "Disponível",
            "low_stock": "Estoque baixo",
            "out_of_stock": "Sem estoque",
        }

        return statuses.get(
            obj.stock_status,
            "Desconhecido",
        )

    def has_add_permission(self, request):

        return False

    def has_change_permission(
        self,
        request,
        obj=None,
    ):

        return False

    def has_delete_permission(
        self,
        request,
        obj=None,
    ):

        return False


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):

    list_display = (
        "stock",
        "movement_type",
        "source",
        "quantity",
        "quantity_before",
        "quantity_after",
        "performed_by",
        "created_at",
    )

    list_filter = (
        "movement_type",
        "source",
        "created_at",
    )

    search_fields = (
        "stock__product__name",
        "stock__product__sku",
        "reference",
        "reason",
        "performed_by__username",
    )

    list_select_related = (
        "stock",
        "stock__product",
        "performed_by",
    )

    readonly_fields = (
        "stock",
        "movement_type",
        "source",
        "quantity",
        "quantity_before",
        "quantity_after",
        "reserved_before",
        "reserved_after",
        "reason",
        "reference",
        "performed_by",
        "created_at",
    )

    date_hierarchy = "created_at"

    ordering = (
        "-created_at",
        "-pk",
    )

    list_per_page = 50

    actions = None

    def has_add_permission(self, request):

        return False

    def has_change_permission(
        self,
        request,
        obj=None,
    ):

        return False

    def has_delete_permission(
        self,
        request,
        obj=None,
    ):

        return False
