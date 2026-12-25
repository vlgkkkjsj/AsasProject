from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.core.exceptions import ValidationError

from .models import Expense

from .services import (
    ExpenseService,
    FinanceService,
)


User = get_user_model()


class FinanceTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="finance_test",
            password="test-password-123",
        )

    def create_expense(self):

        return ExpenseService.create_expense(
            user=self.user,
            request_key=uuid4(),
            description="Compra de papel",
            category=Expense.Category.MATERIAL,
            amount=Decimal("50.00"),
        )

    def test_create_expense(self):

        expense = self.create_expense()

        self.assertEqual(
            expense.status,
            Expense.Status.OPEN,
        )

    def test_pay_expense(self):

        expense = self.create_expense()

        expense = ExpenseService.pay_expense(
            expense,
            self.user,
        )

        self.assertEqual(
            expense.status,
            Expense.Status.PAID,
        )

        self.assertIsNotNone(
            expense.paid_at
        )

    def test_duplicate_payment(self):

        expense = self.create_expense()

        ExpenseService.pay_expense(
            expense,
            self.user,
        )

        with self.assertRaises(ValidationError):

            ExpenseService.pay_expense(
                expense,
                self.user,
            )

    def test_cancel_expense(self):

        expense = self.create_expense()

        expense = ExpenseService.cancel_expense(
            expense,
            self.user,
            "Compra cancelada",
        )

        self.assertEqual(
            expense.status,
            Expense.Status.CANCELLED,
        )

    def test_negative_expense(self):

        with self.assertRaises(ValidationError):

            ExpenseService.create_expense(
                user=self.user,
                request_key=uuid4(),
                description="Inválida",
                category=Expense.Category.OTHER,
                amount=Decimal("-10.00"),
            )

    def test_cash_balance(self):

        expense = self.create_expense()

        ExpenseService.pay_expense(
            expense,
            self.user,
        )

        summary = FinanceService.get_summary()

        self.assertEqual(
            summary["expenses"],
            Decimal("50.00"),
        )

        self.assertEqual(
            summary["cash_balance"],
            Decimal("-50.00"),
        )

    def test_pending_expense(self):

        self.create_expense()

        summary = FinanceService.get_summary()

        self.assertEqual(
            summary["pending_expenses"],
            Decimal("50.00"),
        )

        self.assertEqual(
            summary["expenses"],
            Decimal("0.00"),
        )

    def test_idempotency(self):

        key = uuid4()

        data = {
            "user": self.user,
            "request_key": key,
            "description": "Embalagens",
            "category": Expense.Category.PACKAGING,
            "amount": Decimal("20.00"),
        }

        first = ExpenseService.create_expense(
            **data
        )

        second = ExpenseService.create_expense(
            **data
        )

        self.assertEqual(
            first.pk,
            second.pk,
        )

        self.assertEqual(
            Expense.objects.count(),
            1,
        )