
from decimal import Decimal

from django.test import TestCase

from catalog.models import Category, Product

from .models import StockMovement
from .services import InventoryService
from .exceptions import (
    InvalidQuantityError,
    InsufficientStockError,
    InsufficientReservationError,
    InvalidStockAdjustmentError,
)


class InventoryServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        category = Category.objects.create(
            name="Photocards",
        )

        cls.product = Product.objects.create(
            sku="TEST-001",
            name="Photocard de teste",
            category=category,
            cost_price=Decimal("5.00"),
            sale_price=Decimal("15.00"),
        )

    def setUp(self):

        self.service = InventoryService

    def assert_stock(
        self,
        quantity,
        reserved,
        available,
    ):

        stock = self.service.get_stock(
            self.product,
        )

        self.assertEqual(
            stock.quantity,
            quantity,
        )

        self.assertEqual(
            stock.reserved_quantity,
            reserved,
        )

        self.assertEqual(
            stock.available_quantity,
            available,
        )

    def test_initial_stock(self):

        self.assert_stock(0, 0, 0)

    def test_add_stock(self):

        self.service.add_stock(
            self.product,
            50,
        )

        self.assert_stock(50, 0, 50)

    def test_remove_stock(self):

        self.service.add_stock(
            self.product,
            50,
        )

        self.service.remove_stock(
            self.product,
            5,
        )

        self.assert_stock(45, 0, 45)

    def test_reserve_stock(self):

        self.service.add_stock(
            self.product,
            50,
        )

        self.service.reserve_stock(
            self.product,
            10,
        )

        self.assert_stock(50, 10, 40)

    def test_release_stock(self):

        self.service.add_stock(
            self.product,
            50,
        )

        self.service.reserve_stock(
            self.product,
            10,
        )

        self.service.release_stock(
            self.product,
            3,
        )

        self.assert_stock(50, 7, 43)

    def test_consume_reserved_stock(self):

        self.service.add_stock(
            self.product,
            50,
        )

        self.service.reserve_stock(
            self.product,
            10,
        )

        self.service.consume_reserved_stock(
            self.product,
            2,
        )

        self.assert_stock(48, 8, 40)

    def test_insufficient_stock(self):

        self.service.add_stock(
            self.product,
            10,
        )

        with self.assertRaises(
            InsufficientStockError
        ):

            self.service.remove_stock(
                self.product,
                20,
            )

        self.assert_stock(10, 0, 10)

    def test_reserved_stock_protection(self):

        self.service.add_stock(
            self.product,
            10,
        )

        self.service.reserve_stock(
            self.product,
            8,
        )

        with self.assertRaises(
            InsufficientStockError
        ):

            self.service.remove_stock(
                self.product,
                3,
            )

        self.assert_stock(10, 8, 2)

    def test_insufficient_reservation(self):

        with self.assertRaises(
            InsufficientReservationError
        ):

            self.service.release_stock(
                self.product,
                5,
            )

        self.assert_stock(0, 0, 0)

    def test_invalid_quantity(self):

        for quantity in [0, -1, 1.5, "10", True]:

            with self.subTest(quantity=quantity):

                with self.assertRaises(
                    InvalidQuantityError
                ):

                    self.service.add_stock(
                        self.product,
                        quantity,
                    )

        self.assert_stock(0, 0, 0)

    def test_adjust_stock(self):

        self.service.add_stock(
            self.product,
            50,
        )

        self.service.adjust_stock(
            self.product,
            30,
            reason="Contagem física",
        )

        self.assert_stock(30, 0, 30)

    def test_adjustment_without_reason(self):

        with self.assertRaises(
            InvalidStockAdjustmentError
        ):

            self.service.adjust_stock(
                self.product,
                10,
            )

    def test_adjustment_below_reservation(self):

        self.service.add_stock(
            self.product,
            20,
        )

        self.service.reserve_stock(
            self.product,
            15,
        )

        with self.assertRaises(
            InvalidStockAdjustmentError
        ):

            self.service.adjust_stock(
                self.product,
                10,
                reason="Contagem física",
            )

        self.assert_stock(20, 15, 5)

    def test_low_stock(self):

        self.service.add_stock(
            self.product,
            5,
        )

        self.service.configure_stock(
            self.product,
            minimum_quantity=10,
        )

        stock = self.service.get_stock(
            self.product,
        )

        self.assertTrue(stock.is_low_stock)

        self.assertTrue(
            self.service.get_low_stock_products()
            .filter(product=self.product)
            .exists()
        )

    def test_movement_history(self):

        self.service.add_stock(
            self.product,
            20,
        )

        self.service.remove_stock(
            self.product,
            5,
        )

        history = self.service.get_movement_history(
            self.product,
        )

        self.assertEqual(history.count(), 2)

        latest = history.first()

        self.assertEqual(
            latest.movement_type,
            StockMovement.MovementType.EXIT,
        )

        self.assertEqual(
            latest.quantity_before,
            20,
        )

        self.assertEqual(
            latest.quantity_after,
            15,
        )

    def test_failed_movement_not_registered(self):

        self.service.add_stock(
            self.product,
            10,
        )

        with self.assertRaises(
            InsufficientStockError
        ):

            self.service.remove_stock(
                self.product,
                50,
            )

        history = self.service.get_movement_history(
            self.product,
        )

        self.assertEqual(history.count(), 1)

        self.assert_stock(10, 0, 10)
