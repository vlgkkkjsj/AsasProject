from datetime import timedelta
from decimal import Decimal

from django.db.models import F, Sum
from django.utils import timezone

from catalog.models import Product
from inventory.models import Stock
from production.models import ProductionOrder, RawMaterial
from commerce.models import Sale, SaleItem, Order, Payment, Refund, RefundItem
from finance.models import Expense

ZERO = Decimal("0.00")

def get_month_start():
    return timezone.localdate().replace(day=1)

def get_catalog_stats():

    return {
        "total_products": Product.objects.count(),
    }

def get_inventory_stats():

    stocks = Stock.objects.annotate(
        available=F("quantity") - F("reserved_quantity")
    )

    totals = stocks.aggregate(
        total_quantity=Sum("quantity", default=0),
        total_reserved=Sum("reserved_quantity", default=0),
        total_available=Sum("available", default=0),
    )

    return {
        **totals,

        "total_stocks": stocks.count(),

        "low_stock_count": stocks.filter(
            available__gt=0,
            available__lte=F("minimum_quantity"),
        ).count(),

        "out_of_stock_count": stocks.filter(
            available=0,
        ).count(),

        "critical_stock_count": stocks.filter(
            available__lte=F("minimum_quantity"),
        ).count(),
    }

def get_critical_stocks(limit=5):

    return (
        Stock.objects
        .select_related("product")
        .annotate(
            available=F("quantity") - F("reserved_quantity")
        )
        .filter(
            available__lte=F("minimum_quantity")
        )
        .order_by("available", "product__name")[:limit]
    )

def get_production_stats():

    orders = ProductionOrder.objects.all()

    completed = orders.filter(
        status=ProductionOrder.Status.COMPLETED
    )

    return {
        "total_production_orders": orders.count(),

        "planned_production": orders.filter(
            status=ProductionOrder.Status.PLANNED
        ).count(),

        "production_in_progress": orders.filter(
            status=ProductionOrder.Status.IN_PROGRESS
        ).count(),

        "completed_production": completed.count(),

        "cancelled_production": orders.filter(
            status=ProductionOrder.Status.CANCELLED
        ).count(),

        "total_produced": completed.aggregate(
            total=Sum("produced_quantity", default=0)
        )["total"],

        "total_rejected": completed.aggregate(
            total=Sum("rejected_quantity", default=0)
        )["total"],
    }


def get_active_production(limit=5):

    return (
        ProductionOrder.objects
        .select_related("product")
        .filter(
            status__in=[
                ProductionOrder.Status.PLANNED,
                ProductionOrder.Status.IN_PROGRESS,
            ]
        )
        .order_by("-created_at")[:limit]
    )
def get_material_stats():

    materials = RawMaterial.objects.filter(
        is_active=True
    )

    return {
        "total_materials": materials.count(),

        "critical_materials": materials.filter(
            quantity__lte=F("minimum_quantity")
        ).count(),

        "out_of_stock_materials": materials.filter(
            quantity=0
        ).count(),

        "material_inventory_value": materials.aggregate(
            total=Sum(
                F("quantity") * F("unit_cost"),
                default=ZERO,
            )
        )["total"],
    }

def get_critical_materials(limit=5):

    return (
        RawMaterial.objects
        .filter(
            is_active=True,
            quantity__lte=F("minimum_quantity"),
        )
        .order_by("quantity", "name")[:limit]
    )

def get_completed_sales():

    return Sale.objects.filter(
        completed_at__isnull=False
    )

def get_commerce_stats():

    today = timezone.localdate()
    month_start = get_month_start()

    sales = get_completed_sales()

    monthly_sales = sales.filter(
        completed_at__date__range=(month_start, today)
    )

    revenue = monthly_sales.aggregate(
        total=Sum("total_amount", default=ZERO)
    )["total"]

    sales_count = monthly_sales.count()

    return {
        "sales_count": sales_count,

        "total_sales": sales.count(),

        "today_sales": sales.filter(
            completed_at__date=today
        ).count(),

        "pending_sales": Sale.objects.filter(
            status=Sale.Status.PENDING
        ).count(),

        "monthly_revenue": revenue,

        "average_ticket": (
            revenue / sales_count
        ).quantize(Decimal("0.01"))
        if sales_count else ZERO,
    }


def get_recent_sales(limit=5):

    return (
        get_completed_sales()
        .select_related("operator")
        .order_by("-completed_at")[:limit]
    )


def get_best_sellers(limit=5):

    return (
        SaleItem.objects
        .filter(
            sale__completed_at__date__range=(
                get_month_start(),
                timezone.localdate(),
            )
        )
        .values("product_id", "product_name")
        .annotate(
            sold_quantity=Sum("quantity"),
            revenue=Sum("total_amount"),
        )
        .order_by("-sold_quantity")[:limit]
    )

def get_pending_orders():

    return Order.objects.exclude(
        status__in=[
            Order.Status.DELIVERED,
            Order.Status.CANCELLED,
        ]
    )
def get_order_stats():

    orders = Order.objects.all()

    pending = get_pending_orders()

    return {
        "total_orders": orders.count(),

        "pending_orders": pending.count(),

        "orders_in_production": orders.filter(
            status=Order.Status.IN_PRODUCTION
        ).count(),

        "ready_orders": orders.filter(
            status=Order.Status.READY
        ).count(),

        "delivered_orders": orders.filter(
            status=Order.Status.DELIVERED
        ).count(),

        "overdue_orders": pending.filter(
            delivery_date__lt=timezone.localdate()
        ).count(),
    }


def get_upcoming_orders(limit=5):

    return (
        get_pending_orders()
        .filter(delivery_date__isnull=False)
        .order_by("delivery_date")[:limit]
    )
def get_finance_stats():

    today = timezone.localdate()
    month_start = get_month_start()

    sales = get_completed_sales().filter(
        completed_at__date__range=(month_start, today)
    )

    sale_totals = sales.aggregate(
        revenue=Sum("total_amount", default=ZERO),
        cost=Sum("total_cost", default=ZERO),
    )

    refunds = Refund.objects.filter(
        created_at__date__range=(month_start, today)
    )

    refunded_amount = refunds.aggregate(
        total=Sum("total_amount", default=ZERO)
    )["total"]

    restored_cost = RefundItem.objects.filter(
        refund__in=refunds
    ).aggregate(
        total=Sum("restored_cost", default=ZERO)
    )["total"]

    payments = Payment.objects.filter(
        status__in=[
            Payment.Status.CONFIRMED,
            Payment.Status.PARTIALLY_REFUNDED,
            Payment.Status.REFUNDED,
        ],
        confirmed_at__date__range=(month_start, today),
    )

    payment_fees = payments.aggregate(
        total=Sum("fee_amount", default=ZERO)
    )["total"]

    paid_expenses = Expense.objects.filter(
        status=Expense.Status.PAID,
        paid_at__date__range=(month_start, today),
    ).aggregate(
        total=Sum("amount", default=ZERO)
    )["total"]

    open_expenses = Expense.objects.filter(
        status=Expense.Status.OPEN
    )

    pending_expenses = open_expenses.aggregate(
        total=Sum("amount", default=ZERO)
    )["total"]

    overdue_expenses = open_expenses.filter(
        due_date__lt=today
    ).aggregate(
        total=Sum("amount", default=ZERO)
    )["total"]

    net_revenue = (
        sale_totals["revenue"] - refunded_amount
    )

    net_cost = (
        sale_totals["cost"] - restored_cost
    )

    gross_profit = net_revenue - net_cost

    estimated_result = (
        gross_profit
        - payment_fees
        - paid_expenses
    )

    profit_margin = (
        estimated_result / net_revenue * Decimal("100")
    ).quantize(Decimal("0.01")) if net_revenue > ZERO else ZERO

    return {
        "gross_revenue": sale_totals["revenue"],
        "net_revenue": net_revenue,
        "total_cost": net_cost,
        "refunded_amount": refunded_amount,
        "restored_cost": restored_cost,
        "payment_fees": payment_fees,
        "paid_expenses": paid_expenses,
        "pending_expenses": pending_expenses,
        "overdue_expenses": overdue_expenses,
        "gross_profit": gross_profit,
        "estimated_result": estimated_result,
        "profit_margin": profit_margin,
    }

def get_chart_data(days=7):

    today = timezone.localdate()

    start = today - timedelta(days=days - 1)

    sales = (
        get_completed_sales()
        .filter(
            completed_at__date__range=(start, today)
        )
        .values("completed_at__date")
        .annotate(
            total=Sum("total_amount")
        )
    )

    expenses = (
        Expense.objects
        .filter(
            status=Expense.Status.PAID,
            paid_at__date__range=(start, today),
        )
        .values("paid_at__date")
        .annotate(
            total=Sum("amount")
        )
    )

    sales_map = {
        item["completed_at__date"]: item["total"]
        for item in sales
    }

    expenses_map = {
        item["paid_at__date"]: item["total"]
        for item in expenses
    }

    labels = []
    revenue_data = []
    expense_data = []

    for index in range(days):

        date = start + timedelta(days=index)

        labels.append(
            date.strftime("%d/%m")
        )

        revenue_data.append(
            float(sales_map.get(date, ZERO))
        )

        expense_data.append(
            float(expenses_map.get(date, ZERO))
        )

    return {
        "labels": labels,
        "revenue": revenue_data,
        "expenses": expense_data,
    }