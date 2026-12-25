from django.contrib import admin

from .models import (
    ArtistGroup,
    Category,
    Collection,
    Idol,
    Product,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "is_active",
        "created_at",
    )

    list_filter = ("is_active",)

    search_fields = ("name",)


@admin.register(ArtistGroup)
class ArtistGroupAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "fandom",
        "agency",
        "is_active",
    )

    search_fields = (
        "name",
        "fandom",
        "agency",
    )

    list_filter = ("is_active",)


@admin.register(Idol)
class IdolAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "real_name",
        "group",
        "is_active",
    )

    list_filter = (
        "group",
        "is_active",
    )

    search_fields = (
        "name",
        "real_name",
        "group__name",
    )

    autocomplete_fields = ("group",)


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "group",
        "release_date",
        "is_active",
    )

    list_filter = (
        "group",
        "is_active",
    )

    search_fields = (
        "name",
        "group__name",
    )

    autocomplete_fields = ("group",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "sku",
        "name",
        "category",
        "group",
        "cost_price",
        "sale_price",
        "display_profit",
        "display_margin",
        "status",
    )

    list_filter = (
        "category",
        "group",
        "production_type",
        "status",
        "made_to_order",
    )

    search_fields = (
        "sku",
        "name",
        "group__name",
        "idol__name",
        "collection__name",
    )

    autocomplete_fields = (
        "category",
        "group",
        "idol",
        "collection",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "display_profit",
        "display_margin",
    )

    fieldsets = (
        (
            "Identificação",
            {
                "fields": (
                    "sku",
                    "name",
                    "description",
                    "image",
                    "status",
                ),
            },
        ),
        (
            "Classificação",
            {
                "fields": (
                    "category",
                    "group",
                    "idol",
                    "collection",
                ),
            },
        ),
        (
            "Produção",
            {
                "fields": (
                    "production_type",
                    "made_to_order",
                ),
            },
        ),
        (
            "Precificação",
            {
                "fields": (
                    "cost_price",
                    "sale_price",
                    "display_profit",
                    "display_margin",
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

    @admin.display(description="Ganho unitário")
    def display_profit(self, obj):

        if not obj or obj.sale_price is None:
            return "-"

        return f"R$ {obj.unit_profit:.2f}"

    @admin.display(description="Margem")
    def display_margin(self, obj):

        if not obj or obj.sale_price is None:
            return "-"

        return f"{obj.profit_margin:.2f}%"