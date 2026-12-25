from django.contrib import admin

from commerce.admin import ReadOnlyAdmin

from .models import Expense


@admin.register(Expense)
class ExpenseAdmin(ReadOnlyAdmin):

    list_display = (
        "description",
        "category",
        "amount",
        "status",
        "due_date",
        "created_by",
        "created_at",
    )

    list_filter = (
        "category",
        "status",
        "created_at",
    )

    search_fields = (
        "description",
        "notes",
    )

    ordering = (
        "-created_at",
    )