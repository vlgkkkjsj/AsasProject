from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from commerce.models import (
    Payment,
    Sale,
    Refund,
    RefundItem,
    ZERO,
)

from commerce.exceptions import require

from commerce.services.pricing import money

from .models import Expense


class ExpenseService:

    @staticmethod
    @transaction.atomic
    def create_expense(
        user,
        request_key,
        description,
        category,
        amount,
        due_date=None,
        notes="",
    ):

        amount = money(amount)

        description = description.strip()

        require(
            request_key,
            "Identificador ausente."
        )

        require(
            description,
            "Informe uma descrição."
        )

        require(
            amount > ZERO,
            "A despesa precisa ser positiva."
        )

        require(
            category in Expense.Category.values,
            "Categoria inválida."
        )

        data = {
            "created_by": user,
            "description": description,
            "category": category,
            "amount": amount,
            "due_date": due_date,
            "notes": notes,
        }

        expense, created = (
            Expense.objects.get_or_create(
                request_key=request_key,
                defaults=data,
            )
        )

        require(
            all(
                getattr(expense, key) == value
                for key, value in data.items()
            ),
            "Identificador utilizado em outra despesa."
        )

        expense.full_clean()

        return expense

    @staticmethod
    @transaction.atomic
    def pay_expense(expense, user):

        expense = (
            Expense.objects
            .select_for_update()
            .get(pk=expense.pk)
        )

        require(
            expense.status == Expense.Status.OPEN,
            "A despesa já foi encerrada."
        )

        expense.status = Expense.Status.PAID

        expense.paid_at = timezone.now()

        expense.changed_by = user

        expense.full_clean()

        expense.save()

        return expense

    @staticmethod
    @transaction.atomic
    def cancel_expense(
        expense,
        user,
        reason,
    ):

        expense = (
            Expense.objects
            .select_for_update()
            .get(pk=expense.pk)
        )

        require(
            expense.status == Expense.Status.OPEN,
            "Somente despesas abertas podem ser canceladas."
        )

        require(
            reason.strip(),
            "Informe o motivo do cancelamento."
        )

        expense.status = Expense.Status.CANCELLED

        expense.cancelled_at = timezone.now()

        expense.cancellation_reason = reason.strip()

        expense.changed_by = user

        expense.full_clean()

        expense.save()

        return expense


class FinanceService:

    @staticmethod
    def _total(
        queryset,
        field,
        date_field,
        start=None,
        end=None,
    ):

        if start:

            queryset = queryset.filter(
                **{
                    f"{date_field}__date__gte": start
                }
            )

        if end:

            queryset = queryset.filter(
                **{
                    f"{date_field}__date__lte": end
                }
            )

        return (
            queryset.aggregate(
                total=Sum(field)
            )["total"] or ZERO
        )

    @classmethod
    def get_summary(
        cls,
        start=None,
        end=None,
    ):

        if start and end:

            require(
                start <= end,
                "Período inválido."
            )

        payments = Payment.objects.filter(
            status__in=[
                Payment.Status.CONFIRMED,
                Payment.Status.PARTIALLY_REFUNDED,
                Payment.Status.REFUNDED,
            ]
        )

        income = cls._total(
            payments,
            "amount",
            "confirmed_at",
            start,
            end,
        )

        fees = cls._total(
            payments,
            "fee_amount",
            "confirmed_at",
            start,
            end,
        )

        refunds = cls._total(
            Refund.objects.all(),
            "total_amount",
            "created_at",
            start,
            end,
        )

        expenses = cls._total(
            Expense.objects.filter(
                status=Expense.Status.PAID
            ),
            "amount",
            "paid_at",
            start,
            end,
        )

        sales = Sale.objects.filter(
            completed_at__isnull=False
        )

        gross_revenue = cls._total(
            sales,
            "total_amount",
            "completed_at",
            start,
            end,
        )

        product_cost = cls._total(
            sales,
            "total_cost",
            "completed_at",
            start,
            end,
        )

        returned_revenue = cls._total(
            RefundItem.objects.all(),
            "amount",
            "refund__created_at",
            start,
            end,
        )

        restored_cost = cls._total(
            RefundItem.objects.all(),
            "restored_cost",
            "refund__created_at",
            start,
            end,
        )

        net_revenue = (
            gross_revenue - returned_revenue
        )

        net_product_cost = (
            product_cost - restored_cost
        )

        gross_profit = (
            net_revenue - net_product_cost
        )

        cash_balance = (
            income
            - expenses
            - fees
            - refunds
        )

        pending_expenses = (
            Expense.objects
            .filter(status=Expense.Status.OPEN)
            .aggregate(total=Sum("amount"))
            ["total"] or ZERO
        )

        overdue_expenses = (
            Expense.objects
            .filter(
                status=Expense.Status.OPEN,
                due_date__lt=timezone.localdate(),
            )
            .aggregate(total=Sum("amount"))
            ["total"] or ZERO
        )

        return {
            "income": income,
            "expenses": expenses,
            "fees": fees,
            "refunds": refunds,
            "gross_revenue": gross_revenue,
            "net_revenue": net_revenue,
            "product_cost": net_product_cost,
            "gross_profit": gross_profit,
            "cash_balance": cash_balance,
            "pending_expenses": pending_expenses,
            "overdue_expenses": overdue_expenses,
        }

    @staticmethod
    def expenses_by_category(
        start=None,
        end=None,
    ):

        queryset = Expense.objects.filter(
            status=Expense.Status.PAID
        )

        if start:

            queryset = queryset.filter(
                paid_at__date__gte=start
            )

        if end:

            queryset = queryset.filter(
                paid_at__date__lte=end
            )

        categories = dict(
            Expense.Category.choices
        )

        results = (
            queryset
            .values("category")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )

        return [
            {
                "category": categories.get(
                    row["category"],
                    row["category"],
                ),
                "total": row["total"],
            }
            for row in results
        ]