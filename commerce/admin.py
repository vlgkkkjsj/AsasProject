from django.contrib import admin

from .models import (
    Sale,
    SaleItem,
    Payment,
    Order,
    OrderItem,
    StockReservation,
    Refund,
    RefundItem,
    RefundPayment,
)


class ReadOnlyAdmin(admin.ModelAdmin):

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


@admin.register(Sale)
class SaleAdmin(ReadOnlyAdmin):

    list_display = (
        "code",
        "channel",
        "status",
        "total_amount",
        "operator",
        "created_at",
    )

    list_filter = (
        "channel",
        "status",
        "created_at",
    )

    search_fields = (
        "code",
    )


@admin.register(Order)
class OrderAdmin(ReadOnlyAdmin):

    list_display = (
        "code",
        "customer_name",
        "status",
        "delivery_date",
    )

    list_filter = (
        "status",
    )

    search_fields = (
        "code",
        "customer_name",
    )


for model in [
    SaleItem,
    Payment,
    OrderItem,
    StockReservation,
    Refund,
    RefundItem,
    RefundPayment,
]:

    admin.site.register(
        model,
        ReadOnlyAdmin,
    )