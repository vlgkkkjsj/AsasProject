from django.db.models import Q, Sum
from django.utils import timezone

from .models import (
    Sale,
    Order,
    ZERO,
)


def get_sales(search="", status=""):

    queryset = (
        Sale.objects
        .select_related("operator")
        .order_by("-created_at")
    )

    if search:

        queryset = queryset.filter(
            Q(code__icontains=search)
            | Q(order__customer_name__icontains=search)
            | Q(items__product_name__icontains=search)
        ).distinct()

    if status:

        queryset = queryset.filter(
            status=status
        )

    return queryset


def get_orders(search=""):

    queryset = (
        Order.objects
        .select_related("sale")
        .order_by("-created_at")
    )

    if search:

        queryset = queryset.filter(
            Q(code__icontains=search)
            | Q(customer_name__icontains=search)
        )

    return queryset


def get_commercial_stats():

    today = timezone.localdate()

    sales = Sale.objects.filter(
        completed_at__date=today,
        status__in=[
            Sale.Status.COMPLETED,
            Sale.Status.PARTIALLY_REFUNDED,
            Sale.Status.REFUNDED,
        ],
    )

    return {
        "sales_today": sales.count(),

        "revenue_today": (
            sales.aggregate(
                total=Sum("total_amount")
            )["total"] or ZERO
        ),

        "pending_sales": Sale.objects.filter(
            status=Sale.Status.PENDING
        ).count(),

        "pending_orders": Order.objects.exclude(
            status__in=[
                Order.Status.DELIVERED,
                Order.Status.CANCELLED,
            ]
        ).count(),
    }