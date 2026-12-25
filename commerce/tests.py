from decimal import Decimal
from uuid import uuid4

from django.test import TestCase

from django.contrib.auth import get_user_model

from django.core.exceptions import ValidationError

from .models import (
    Sale,
    Payment,
)

from .services import (
    CartService,
    PaymentService,
    SaleService,
)

from .services.pricing import (
    money,
    units,
)

from .pdf import PDFService


User = get_user_model()


class CommerceTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="commerce_test",
            password="test-password-123",
        )

        self.sale = CartService.create_sale(
            user=self.user,
        )

    def test_create_sale(self):

        self.assertEqual(
            self.sale.status,
            Sale.Status.DRAFT,
        )

    def test_sale_code(self):

        self.assertTrue(
            self.sale.code.startswith("VEN-")
        )

    def test_negative_money(self):

        with self.assertRaises(ValidationError):

            money("-10.00")

    def test_invalid_quantity(self):

        with self.assertRaises(ValidationError):

            units(0)

    def test_empty_sale(self):

        with self.assertRaises(ValidationError):

            SaleService.prepare_sale(
                self.sale,
                self.user,
            )

    def test_duplicate_sale(self):

        key = uuid4()

        first = CartService.create_sale(
            user=self.user,
            request_key=key,
        )

        second = CartService.create_sale(
            user=self.user,
            request_key=key,
        )

        self.assertEqual(
            first.pk,
            second.pk,
        )

    def test_payment_before_prepare(self):

        with self.assertRaises(ValidationError):

            PaymentService.register_payment(
                sale=self.sale,
                user=self.user,
                method=Payment.Method.PIX,
                amount=Decimal("10.00"),
                request_key=uuid4(),
            )

    def test_cancel_draft(self):

        sale = SaleService.cancel_sale(
            sale=self.sale,
            user=self.user,
            reason="Venda de teste",
            request_key=uuid4(),
        )

        self.assertEqual(
            sale.status,
            Sale.Status.CANCELLED,
        )

    def test_pdf_generation(self):

        response = PDFService.sale_receipt(
            self.sale
        )

        content = b"".join(
            response.streaming_content
        )

        self.assertEqual(
            response["Content-Type"],
            "application/pdf",
        )

        self.assertTrue(
            content.startswith(b"%PDF")
        )

        response.close()