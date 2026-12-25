
from decimal import Decimal

from django.test import TestCase

from catalog.models import Category, Product
from inventory.models import StockMovement
from inventory.services import InventoryService

from production.models import (
    RawMaterial,
    MaterialMovement,
    BillOfMaterials,
    BillOfMaterialsItem,
    ProductionOrder,
)

from production.services import (
    MaterialService,
    BillOfMaterialsService,
    ProductionService,
)

from production.exceptions import (
    ProductionError,
    InvalidMaterialQuantityError,
    InvalidMaterialCostError,
    InsufficientMaterialError,
    InvalidBillOfMaterialsError,
    InvalidProductionQuantityError,
    InvalidProductionStatusError,
    ProductionAlreadyCompletedError,
    InactiveMaterialError,
)


class ProductionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.category = Category.objects.create(
            name="Photocards"
        )

        cls.product = Product.objects.create(
            sku="PROD-TEST-001",
            name="Photocard BTS",
            category=cls.category,
            cost_price=Decimal("2.00"),
            sale_price=Decimal("10.00"),
        )

        cls.paper = RawMaterial.objects.create(
            code="MAT-001",
            name="Papel fotográfico",
            unit=RawMaterial.Unit.SHEET,
            minimum_quantity=Decimal("10"),
        )

        cls.plastic = RawMaterial.objects.create(
            code="MAT-002",
            name="Plástico protetor",
            unit=RawMaterial.Unit.UNIT,
        )

        MaterialService.add_material(
            cls.paper,
            Decimal("100"),
            unit_cost=Decimal("0.50"),
        )

        MaterialService.add_material(
            cls.plastic,
            Decimal("50"),
            unit_cost=Decimal("0.30"),
        )

        cls.bom = BillOfMaterials.objects.create(
            product=cls.product,
            name="Ficha técnica Photocard",
            labor_cost=Decimal("0.50"),
            overhead_cost=Decimal("0.10"),
            estimated_minutes=2,
        )

        BillOfMaterialsItem.objects.create(
            bill_of_materials=cls.bom,
            material=cls.paper,
            quantity=Decimal("0.25"),
        )

        BillOfMaterialsItem.objects.create(
            bill_of_materials=cls.bom,
            material=cls.plastic,
            quantity=Decimal("1"),
        )

    def assert_material_quantity(
        self,
        material,
        expected,
    ):

        material.refresh_from_db()

        self.assertEqual(
            material.quantity,
            Decimal(str(expected)),
        )

    def create_started_order(self, quantity=10):

        order = ProductionService.create_order(
            self.product,
            quantity,
        )

        order = ProductionService.plan_order(order)

        return ProductionService.start_order(order)

    # MATERIAL SERVICE

    def test_01_material_entry(self):

        movement = MaterialService.add_material(
            self.paper,
            Decimal("20"),
            unit_cost=Decimal("0.50"),
        )

        self.assert_material_quantity(self.paper, 120)

        self.assertEqual(
            movement.movement_type,
            MaterialMovement.MovementType.ENTRY,
        )

        self.assertEqual(
            movement.quantity_before,
            Decimal("100"),
        )

        self.assertEqual(
            movement.quantity_after,
            Decimal("120"),
        )

    def test_02_weighted_average_cost(self):

        MaterialService.add_material(
            self.paper,
            Decimal("50"),
            unit_cost=Decimal("0.80"),
        )

        self.paper.refresh_from_db()

        self.assertEqual(
            self.paper.unit_cost,
            Decimal("0.600000"),
        )

    def test_03_material_exit(self):

        movement = MaterialService.remove_material(
            self.paper,
            Decimal("10"),
        )

        self.assert_material_quantity(self.paper, 90)

        self.assertEqual(
            movement.movement_type,
            MaterialMovement.MovementType.EXIT,
        )

    def test_04_material_consumption(self):

        movement = MaterialService.consume_material(
            self.paper,
            Decimal("5"),
        )

        self.assert_material_quantity(self.paper, 95)

        self.assertEqual(
            movement.movement_type,
            MaterialMovement.MovementType.CONSUMPTION,
        )

    def test_05_material_loss(self):

        movement = MaterialService.register_loss(
            self.paper,
            Decimal("2"),
            reason="Material danificado",
        )

        self.assert_material_quantity(self.paper, 98)

        self.assertEqual(
            movement.movement_type,
            MaterialMovement.MovementType.LOSS,
        )

    def test_06_insufficient_material(self):

        with self.assertRaises(
            InsufficientMaterialError
        ):

            MaterialService.remove_material(
                self.paper,
                Decimal("500"),
            )

        self.assert_material_quantity(self.paper, 100)

    def test_07_invalid_quantity(self):

        for quantity in (
            0,
            -1,
            True,
            "abc",
            "0.00001",
            "NaN",
        ):

            with self.subTest(quantity=quantity):

                with self.assertRaises(
                    InvalidMaterialQuantityError
                ):

                    MaterialService.validate_quantity(
                        quantity
                    )

    def test_08_invalid_cost(self):

        for cost in (-1, True, "abc", "Infinity"):

            with self.subTest(cost=cost):

                with self.assertRaises(
                    InvalidMaterialCostError
                ):

                    MaterialService.validate_cost(cost)

    def test_09_material_adjustment(self):

        MaterialService.adjust_material(
            self.paper,
            Decimal("75"),
            reason="Conferência física",
        )

        self.assert_material_quantity(self.paper, 75)

    def test_10_inactive_material(self):

        self.paper.is_active = False
        self.paper.save()

        with self.assertRaises(InactiveMaterialError):

            MaterialService.add_material(
                self.paper,
                Decimal("10"),
            )

    # BILL OF MATERIALS SERVICE

    def test_11_get_bom(self):

        bom = BillOfMaterialsService.get_bom(
            self.product
        )

        self.assertEqual(bom.pk, self.bom.pk)

    def test_12_material_requirements(self):

        requirements = (
            BillOfMaterialsService.calculate_requirements(
                self.bom,
                20,
            )
        )

        quantities = {
            item["material_id"]: item["required_quantity"]
            for item in requirements
        }

        self.assertEqual(
            quantities[self.paper.pk],
            Decimal("5"),
        )

        self.assertEqual(
            quantities[self.plastic.pk],
            Decimal("20"),
        )

    def test_13_production_cost(self):

        result = BillOfMaterialsService.calculate_cost(
            self.bom,
            20,
        )

        self.assertEqual(
            result["material_cost"],
            Decimal("8.50"),
        )

        self.assertEqual(
            result["total_cost"],
            Decimal("20.50"),
        )

        self.assertEqual(
            result["unit_cost"],
            Decimal("1.025"),
        )

    def test_14_production_capacity(self):

        result = (
            BillOfMaterialsService.calculate_capacity(
                self.bom
            )
        )

        self.assertEqual(
            result["maximum_quantity"],
            50,
        )

        self.assertEqual(
            result["limiting_material"],
            self.plastic.name,
        )

    def test_15_material_availability(self):

        self.assertTrue(
            BillOfMaterialsService.check_availability(
                self.bom,
                20,
            )
        )

        self.assertFalse(
            BillOfMaterialsService.check_availability(
                self.bom,
                100,
            )
        )

    def test_16_material_shortages(self):

        shortages = BillOfMaterialsService.get_shortages(
            self.bom,
            100,
        )

        self.assertEqual(len(shortages), 1)

        self.assertEqual(
            shortages[0]["shortage"],
            Decimal("50"),
        )

    def test_17_validate_all_bom_items(self):

        self.plastic.is_active = False
        self.plastic.save()

        with self.assertRaises(InactiveMaterialError):

            BillOfMaterialsService.validate_bom(
                self.bom
            )

    # PRODUCTION SERVICE

    def test_18_create_order(self):

        order = ProductionService.create_order(
            self.product,
            10,
        )

        self.assertEqual(
            order.status,
            ProductionOrder.Status.DRAFT,
        )

        self.assertEqual(
            order.planned_quantity,
            10,
        )

        self.assertEqual(
            order.consumptions.count(),
            2,
        )

    def test_19_start_order(self):

        order = self.create_started_order()

        self.assertEqual(
            order.status,
            ProductionOrder.Status.IN_PROGRESS,
        )

        self.assertIsNotNone(order.started_at)

    def test_20_complete_order(self):

        order = self.create_started_order()

        initial_stock = (
            InventoryService.get_available_stock(
                self.product
            )
        )

        order = ProductionService.complete_order(
            order,
            produced_quantity=10,
        )

        self.assertEqual(
            order.status,
            ProductionOrder.Status.COMPLETED,
        )

        self.assert_material_quantity(
            self.paper,
            Decimal("97.5"),
        )

        self.assert_material_quantity(
            self.plastic,
            Decimal("40"),
        )

        self.assertEqual(
            InventoryService.get_available_stock(
                self.product
            ),
            initial_stock + 10,
        )

        self.assertEqual(
            order.total_actual_cost,
            Decimal("10.25"),
        )

        self.assertTrue(
            StockMovement.objects.filter(
                reference=order.code,
                source=StockMovement.Source.PRODUCTION,
            ).exists()
        )

    def test_21_rejected_products_and_waste(self):

        order = self.create_started_order()

        order = ProductionService.complete_order(
            order,
            produced_quantity=8,
            rejected_quantity=2,
            actual_consumptions={
                self.paper.pk: {
                    "consumed_quantity": Decimal("3"),
                    "waste_quantity": Decimal("0.5"),
                },
                self.plastic.pk: {
                    "consumed_quantity": Decimal("10"),
                    "waste_quantity": Decimal("2"),
                },
            },
        )

        self.assertEqual(
            order.production_efficiency,
            Decimal("80"),
        )

        self.assert_material_quantity(self.paper, 97)

        self.assertEqual(
            InventoryService.get_available_stock(
                self.product
            ),
            8,
        )

        self.assertEqual(
            MaterialMovement.objects.filter(
                reference=order.code,
                movement_type=(
                    MaterialMovement.MovementType.LOSS
                ),
            ).count(),
            2,
        )

    def test_22_duplicate_completion(self):

        order = self.create_started_order()

        order = ProductionService.complete_order(
            order,
            produced_quantity=10,
        )

        with self.assertRaises(
            ProductionAlreadyCompletedError
        ):

            ProductionService.complete_order(
                order,
                produced_quantity=10,
            )

        self.assertEqual(
            InventoryService.get_available_stock(
                self.product
            ),
            10,
        )

    def test_23_cancel_order(self):

        order = self.create_started_order()

        order = ProductionService.cancel_order(
            order,
            reason="Pedido cancelado",
        )

        self.assertEqual(
            order.status,
            ProductionOrder.Status.CANCELLED,
        )

        self.assert_material_quantity(self.paper, 100)
        self.assert_material_quantity(self.plastic, 50)

    def test_24_invalid_production_output(self):

        order = self.create_started_order()

        with self.assertRaises(
            InvalidProductionQuantityError
        ):

            ProductionService.complete_order(
                order,
                produced_quantity=15,
            )

    def test_25_production_rollback(self):

        order = self.create_started_order()

        MaterialService.remove_material(
            self.plastic,
            Decimal("45"),
        )

        with self.assertRaises(
            InsufficientMaterialError
        ):

            ProductionService.complete_order(
                order,
                produced_quantity=10,
            )

        self.assert_material_quantity(self.paper, 100)
        self.assert_material_quantity(self.plastic, 5)

        order.refresh_from_db()

        self.assertEqual(
            order.status,
            ProductionOrder.Status.IN_PROGRESS,
        )

        self.assertFalse(
            MaterialMovement.objects.filter(
                reference=order.code
            ).exists()
        )

        self.assertEqual(
            InventoryService.get_available_stock(
                self.product
            ),
            0,
        )
