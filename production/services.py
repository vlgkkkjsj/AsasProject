from decimal import Decimal, InvalidOperation,ROUND_HALF_UP
from django.db import transaction
from django.db.models import F,Sum,DecimalField,ExpressionWrapper

from production.models import (
    RawMaterial,
    MaterialMovement,
    BillOfMaterials,
    BillOfMaterialsItem,
    ProductionOrder,
    ProductionConsumption,
)
from production.exceptions import (
    ProductionError,
    InvalidMaterialQuantityError,
    InsufficientMaterialError,
    InvalidMaterialCostError,
    InvalidBillOfMaterialsError,
    InvalidProductionQuantityError,
    InvalidProductionStatusError,
    ProductionAlreadyCompletedError,
    InactiveMaterialError,
)
from decimal import ROUND_CEILING, ROUND_FLOOR
from uuid import uuid4

from django.utils import timezone

from inventory.services import InventoryService
from inventory.models import StockMovement

class MaterialService:
    QUANTITY_PRECISION = Decimal("0.0001")
    COST_PRECISION = Decimal("0.000001")

    @classmethod
    def validate_quantity(cls,quantity,allow_zero=False):
        try:
            if isinstance(quantity,bool):
                raise InvalidOperation
            value = Decimal(str(quantity))

            if not value.is_finite():
                raise InvalidOperation
            if value < 0 :
                raise InvalidOperation
            rounded = value.quantize(
                cls.QUANTITY_PRECISION,
                rounding=ROUND_HALF_UP
            )
            if rounded != value:
                raise InvalidOperation
            if rounded >= Decimal("10000000000"):
                raise InvalidOperation
            
        except (InvalidOperation,ValueError,TypeError):
            raise InvalidMaterialQuantityError(
                "Quantidade de material inválida."
            )
        if not allow_zero and rounded <= 0:
            raise InvalidMaterialQuantityError(
                "A quantidade deve ser maior que zero. "
            )
        return rounded
    @classmethod
    def validate_cost(cls,cost):
        try:
            if isinstance(cost,bool):
                raise InvalidOperation
            value = Decimal(str(cost))

            if not value.is_finite() or value < 0:
                raise InvalidOperation
            rounded = value.quantize(
                cls.COST_PRECISION,
                rounding=ROUND_HALF_UP,
            )
            if rounded >= Decimal("100000000"):
                raise InvalidOperation
            return rounded
        except(InvalidOperation,ValueError,TypeError):
            raise InvalidMaterialCostError(
                "Custo de material inválido"
            )
    @staticmethod
    def get_material(material):
        return RawMaterial.objects.get(pk=material.pk)

    @staticmethod
    def _get_locked_material(material):
        return(
            RawMaterial.objects 
            .select_for_update()
            .get(pk=material.pk)
        )

    @staticmethod
    def _validate_active(material):
        if not material.is_active:
            raise InactiveMaterialError(
                f"O material {material.name} está inativo."
            )

    @staticmethod
    def _register_movement(
        material,
        movement_type,
        quantity,
        quantity_before,
        unit_cost,
        user=None,
        reason="",
        reference="",
    ):
        movement = MaterialMovement(
            material=material,
            movement_type=movement_type,
            quantity=quantity,
            quantity_before=quantity_before,
            quantity_after=material.quantity,
            unit_cost=unit_cost,
            performed_by=user,
            reason=reason,
            reference=reference,
        )
    
        movement.full_clean()
        movement.save()
    
        return movement
    @classmethod
    def calculate_average_cost(
        cls,
        current_quantity,
        current_cost,
        incoming_quantity,
        incoming_cost,
    ):
        current_quantity = cls.validate_quantity(
            current_quantity,
            allow_zero=True
        )
        incoming_quantity = cls.validate_quantity(
            incoming_quantity,
        )
        current_cost = cls.validate_cost(current_cost)
        incoming_cost = cls.validate_cost(incoming_cost)

        total_quantity = current_quantity + incoming_quantity
        current_value = current_quantity * current_cost
        incoming_value = incoming_quantity * incoming_cost

        average_cost = (
            current_value  + incoming_value
        )/ total_quantity
        return cls.validate_cost(average_cost)

    @classmethod
    @transaction.atomic
    def add_material(
        cls,
        material,
        quantity,
        unit_cost = None,
        user=None,
        reason = "",
        reference = "",
    ):
        quantity = cls.validate_quantity(quantity)
        material = cls._get_locked_material(material)
        cls._validate_active(material)
        quantity_before = material.quantity

        if unit_cost is None:
            unit_cost = material.unit_cost
        unit_cost = cls.validate_cost(unit_cost)

        average_cost = cls.calculate_average_cost(
            current_quantity=material.quantity,
            current_cost=material.unit_cost,
            incoming_quantity=quantity,
            incoming_cost=unit_cost,
        )
        material.quantity += quantity
        material.unit_cost = average_cost
        material.full_clean()

        material.save(
            update_fields=[
                "quantity",
                "unit_cost",
                "updated_at",
            ]
        )
        return cls._register_movement(
            material=material,
            movement_type=MaterialMovement.MovementType.ENTRY,
            quantity=quantity,
            quantity_before =  quantity_before,
            unit_cost=unit_cost,
            user=user,
            reason=reason,
            reference=reference
        )
    @classmethod
    @transaction.atomic
    def _remove_material(
        cls,
        material,
        quantity,
        movement_type,
        user=None,
        reason="",
        reference = "",
    ):
        quantity = cls.validate_quantity(quantity)

        allowed_types = [
            MaterialMovement.MovementType.EXIT,
            MaterialMovement.MovementType.CONSUMPTION,
            MaterialMovement.MovementType.LOSS,
        ]
        if movement_type not in allowed_types:
            raise ProductionError(
                "Tipo de saída de material inválido."
            )
        material = cls._get_locked_material(material)
        cls._validate_active(material)
        if quantity > material.quantity:
            raise InsufficientMaterialError(
                f"Estoque insuficiente de {material.name}. "
                f"Disponivel: {material.quantity}. "
                f"Solicitado: {quantity}"
            )
        quantity_before = material.quantity

        unit_cost = material.unit_cost
        material.quantity-= quantity
        material.full_clean()
        material.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )
        return cls._register_movement(
            material=material,
            movement_type=movement_type,
            quantity=quantity,
            quantity_before=quantity_before,
            unit_cost=unit_cost,
            user=user,
            reason=reason,
            reference=reference,
        )

    @classmethod
    def remove_material(cls, material, quantity, **kwargs):

        return cls._remove_material(
            material=material,
            quantity=quantity,
            movement_type=MaterialMovement.MovementType.EXIT,
            **kwargs,
        )


    @classmethod
    def consume_material(cls, material, quantity, **kwargs):
    
        return cls._remove_material(
            material=material,
            quantity=quantity,
            movement_type=MaterialMovement.MovementType.CONSUMPTION,
            **kwargs,
        )
    

    @classmethod
    def register_loss(
        cls,
        material,
        quantity,
        reason,
        **kwargs,
    ):

        if not reason.strip():

            raise ProductionError(
                "Informe o motivo da perda."
            )

        return cls._remove_material(
            material=material,
            quantity=quantity,
            movement_type=MaterialMovement.MovementType.LOSS,
            reason=reason,
            **kwargs,
        )

    @classmethod
    @transaction.atomic
    def adjust_material(
        cls,
        material,
        new_quantity,
        reason,
        user=None,
        reference="",
    ):
        new_quantity = cls.validate_quantity(
            new_quantity,
            allow_zero=True,
        )

        if not reason.strip():

            raise ProductionError(
                "Informe o motivo do ajuste."
            )

        material = cls._get_locked_material(material)

        cls._validate_active(material)

        quantity_before = material.quantity

        difference = abs(
            new_quantity - quantity_before
        )

        if difference == 0:

            return None

        material.quantity = new_quantity

        material.full_clean()

        material.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        return cls._register_movement(
            material=material,
            movement_type=MaterialMovement.MovementType.ADJUSTMENT,
            quantity=difference,
            quantity_before=quantity_before,
            unit_cost=material.unit_cost,
            user=user,
            reason=reason,
            reference=reference,
        )

    @classmethod
    @transaction.atomic
    def configure_material(
        cls,
        material,
        minimum_quantity,
        location="",
        supplier="",
    ):

        minimum_quantity = cls.validate_quantity(
            minimum_quantity,
            allow_zero=True,
        )

        material = cls._get_locked_material(material)

        material.minimum_quantity = minimum_quantity

        material.location = location.strip()

        material.supplier = supplier.strip()

        material.full_clean()

        material.save(
            update_fields=[
                "minimum_quantity",
                "location",
                "supplier",
                "updated_at",
            ]
        )

        return material

    @staticmethod
    def get_low_stock_materials():

        return RawMaterial.objects.filter(
            is_active=True,
            quantity__lte=F("minimum_quantity"),
            quantity__gt=0,
        ).order_by("quantity", "name")

    @staticmethod
    def get_out_of_stock_materials():

        return RawMaterial.objects.filter(
            is_active=True,
            quantity=0,
        ).order_by("name")

    @staticmethod
    def get_movement_history(material):

        return (
            MaterialMovement.objects
            .filter(material=material)
            .select_related(
                "material",
                "performed_by",
            )
            .order_by("-created_at", "-pk")
        )

    @staticmethod
    def get_inventory_value():

        expression = ExpressionWrapper(
            F("quantity") * F("unit_cost"),
            output_field=DecimalField(
                max_digits=30,
                decimal_places=10,
            ),
        )

        result = RawMaterial.objects.aggregate(
            total=Sum(expression)
        )

        return result["total"] or Decimal("0")

class BillOfMaterialsService:
    @staticmethod
    def validate_production_quantity(quantity):

        if type(quantity) is not int or quantity <= 0:

            raise InvalidProductionQuantityError(
                "A quantidade de produção deve ser "
                "um número inteiro positivo."
            )

        return quantity
    @staticmethod
    def get_bom(product):
        try:
            return BillOfMaterials.objects.get(
                product=product,
                is_active = True,
            )
        except BillOfMaterials.DoesNotExist:
            raise InvalidBillOfMaterialsError(
                f"O produto {product.name} não possui "
                "uma ficha técnica ativa."
            )

    @staticmethod
    def validate_bom(bom):

        if not bom.is_active:

            raise InvalidBillOfMaterialsError(
                "A ficha técnica está inativa."
            )

        items = list(
            bom.items.select_related("material")
        )

        if not items:

            raise InvalidBillOfMaterialsError(
                "A ficha técnica não possui componentes."
            )

        for item in items:

            if not item.material.is_active:

                raise InactiveMaterialError(
                    f"O material {item.material.name} "
                    "está inativo."
                )

            if item.quantity <= 0:

                raise InvalidBillOfMaterialsError(
                    "Quantidade de componente inválida."
                )

        return items

    @classmethod
    def calculate_requirements(cls, bom, quantity):
    
        quantity = cls.validate_production_quantity(
            quantity
        )
    
        items = cls.validate_bom(bom)
    
        requirements = []
    
        for item in items:
        
            required_quantity = (
                item.required_quantity * quantity
            ).quantize(
                MaterialService.QUANTITY_PRECISION,
                rounding=ROUND_CEILING,
            )
    
            required_quantity = (
                MaterialService.validate_quantity(
                    required_quantity
                )
            )
    
            available_quantity = item.material.quantity
    
            shortage = max(
                Decimal("0"),
                required_quantity - available_quantity,
            )
    
            requirements.append({
                "material": item.material,
                "material_id": item.material_id,
                "material_name": item.material.name,
                "unit": item.material.unit,
                "required_quantity": required_quantity,
                "available_quantity": available_quantity,
                "shortage": shortage,
                "unit_cost": item.material.unit_cost,
                "total_cost": (
                    required_quantity
                    * item.material.unit_cost
                ),
                "is_available": shortage == 0,
            })
    
        return requirements

    @classmethod
    def calculate_cost(cls,bom,quantity):
        requirements = cls.calculate_requirements(
            bom,
            quantity,
        )
        material_cost = sum(
            (
                item["total_cost"]
                for item in requirements
            ),
            Decimal("0"),
        )
        labor_cost = bom.labor_cost * quantity

        overhead_cost = bom.overhead_cost * quantity
        total_cost = (
            material_cost
            + labor_cost
            + overhead_cost
        )
        return {
            "quantity": quantity,
            "material_cost": material_cost,
            "labor_cost":labor_cost,
            "overhead_cost": overhead_cost,
            "total_cost": total_cost,
            "unit_cost": total_cost/quantity,
            "estimated_minutes":(
                bom.estimated_minutes*quantity
            ),
        }
    @classmethod
    def calculate_capacity(cls,bom):
        items = cls.validate_bom(bom)
        capacities = []
        for item in items:
            required_quantity = item.required_quantity

            capacity = int(
                (
                    item.material.quantity
                    / required_quantity
                ).to_integral_value(
                    rounding=ROUND_FLOOR
                )
            )
            capacities.append({
                "material": item.material,
                "material_name":item.material.name,
                "available_quantity":(
                    item.material.quantity
                ),
                "required_per_unit":required_quantity,
                "capacity": capacity
            })
        limiting_material = min(
            capacities,
            key=lambda item: item["capacity"],
        )
        return{
            "maximum_quantity":(
                limiting_material["capacity"]
            ),
            "limiting_material":(
                limiting_material["material_name"]
            ),
            "materials":capacities,
        }
    @classmethod
    def check_availability(cls, bom, quantity):

        requirements = cls.calculate_requirements(
            bom,
            quantity,
        )

        return all(
            item["is_available"]
            for item in requirements
        )
    @classmethod
    def get_shortages(cls,bom,quantity):
        requirements = cls.calculate_requirements(
            bom,
            quantity,
        )
        return[
            item
            for item in requirements
            if not item["is_available"]
        ]

class ProductionService:

    COST_PRECISION = Decimal("0.0001")

    @staticmethod
    def generate_code():

        return f"OP-{uuid4().hex[:12].upper()}"

    @staticmethod
    def _get_locked_order(order):

        return (
            ProductionOrder.objects
            .select_for_update()
            .get(pk=order.pk)
        )

    @classmethod
    def _round_cost(cls, value):

        return value.quantize(
            cls.COST_PRECISION,
            rounding=ROUND_HALF_UP,
        )

    @classmethod
    @transaction.atomic
    def create_order(
        cls,
        product,
        quantity,
        user=None,
        planned_date=None,
        notes="",
    ):

        quantity = (
            BillOfMaterialsService
            .validate_production_quantity(quantity)
        )

        bom = BillOfMaterialsService.get_bom(product)

        requirements = (
            BillOfMaterialsService
            .calculate_requirements(bom, quantity)
        )

        estimated_cost = sum(
            (
                item["total_cost"]
                for item in requirements
            ),
            Decimal("0"),
        )

        estimated_cost += (
            bom.labor_cost + bom.overhead_cost
        ) * quantity

        order = ProductionOrder(
            code=cls.generate_code(),
            product=product,
            bill_of_materials=bom,
            planned_quantity=quantity,
            estimated_cost=cls._round_cost(
                estimated_cost
            ),
            status=ProductionOrder.Status.DRAFT,
            planned_date=planned_date,
            notes=notes,
            created_by=user,
        )

        order.full_clean()
        order.save()

        for item in requirements:

            consumption = ProductionConsumption(
                production_order=order,
                material=item["material"],
                planned_quantity=(
                    item["required_quantity"]
                ),
                unit_cost=item["unit_cost"],
            )

            consumption.full_clean()
            consumption.save()

        return order

    @classmethod
    @transaction.atomic
    def plan_order(cls, order):

        order = cls._get_locked_order(order)

        if order.status != ProductionOrder.Status.DRAFT:

            raise InvalidProductionStatusError(
                "Somente rascunhos podem ser planejados."
            )

        order.status = ProductionOrder.Status.PLANNED

        order.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        return order

    @classmethod
    def _check_materials(cls, order):

        consumptions = list(
            order.consumptions
            .select_related("material")
            .order_by("material_id")
        )

        if not consumptions:

            raise InvalidBillOfMaterialsError(
                "A ordem não possui materiais planejados."
            )

        for consumption in consumptions:

            material = consumption.material

            if not material.is_active:

                raise InactiveMaterialError(
                    f"O material {material.name} "
                    "está inativo."
                )

            if (
                material.quantity
                < consumption.planned_quantity
            ):

                raise InsufficientMaterialError(
                    f"Material insuficiente: "
                    f"{material.name}."
                )

        return consumptions

    @classmethod
    @transaction.atomic
    def start_order(cls, order):

        order = cls._get_locked_order(order)

        if order.status != ProductionOrder.Status.PLANNED:

            raise InvalidProductionStatusError(
                "A ordem precisa estar planejada."
            )

        cls._check_materials(order)

        order.status = (
            ProductionOrder.Status.IN_PROGRESS
        )

        order.started_at = timezone.now()

        order.save(
            update_fields=[
                "status",
                "started_at",
                "updated_at",
            ]
        )

        return order

    @staticmethod
    def _validate_output(
        order,
        produced_quantity,
        rejected_quantity,
    ):

        for quantity in (
            produced_quantity,
            rejected_quantity,
        ):

            if type(quantity) is not int or quantity < 0:

                raise InvalidProductionQuantityError(
                    "Quantidade produzida ou rejeitada "
                    "inválida."
                )

        total = (
            produced_quantity + rejected_quantity
        )

        if total <= 0:

            raise InvalidProductionQuantityError(
                "Informe a quantidade fabricada "
                "ou rejeitada."
            )

        if total > order.planned_quantity:

            raise InvalidProductionQuantityError(
                "A quantidade total ultrapassa "
                "o planejamento."
            )

    @classmethod
    @transaction.atomic
    def complete_order(
        cls,
        order,
        produced_quantity,
        rejected_quantity=0,
        actual_consumptions=None,
        labor_cost=None,
        overhead_cost=None,
        user=None,
    ):

        order = cls._get_locked_order(order)

        if order.status == ProductionOrder.Status.COMPLETED:

            raise ProductionAlreadyCompletedError(
                "Esta ordem já foi concluída."
            )

        if order.status != ProductionOrder.Status.IN_PROGRESS:

            raise InvalidProductionStatusError(
                "A ordem precisa estar em produção."
            )

        cls._validate_output(
            order,
            produced_quantity,
            rejected_quantity,
        )

        consumptions = list(
            order.consumptions.order_by("material_id")
        )

        if not consumptions:

            raise InvalidBillOfMaterialsError(
                "A ordem não possui componentes."
            )

        if actual_consumptions is None:

            actual_consumptions = {}

        valid_material_ids = {
            item.material_id
            for item in consumptions
        }

        if set(actual_consumptions) - valid_material_ids:

            raise InvalidBillOfMaterialsError(
                "Foi informado um material que não "
                "pertence à ordem de produção."
            )

        material_cost = Decimal("0")

        for consumption in consumptions:

            material = (
                RawMaterial.objects
                .select_for_update()
                .get(pk=consumption.material_id)
            )

            MaterialService._validate_active(material)

            data = actual_consumptions.get(
                material.pk,
                {},
            )

            consumed_quantity = (
                MaterialService.validate_quantity(
                    data.get(
                        "consumed_quantity",
                        consumption.planned_quantity,
                    ),
                    allow_zero=True,
                )
            )

            waste_quantity = (
                MaterialService.validate_quantity(
                    data.get(
                        "waste_quantity",
                        Decimal("0"),
                    ),
                    allow_zero=True,
                )
            )

            if waste_quantity > consumed_quantity:

                raise InvalidMaterialQuantityError(
                    "A perda não pode ultrapassar "
                    "o consumo total."
                )

            if consumed_quantity > material.quantity:

                raise InsufficientMaterialError(
                    f"Estoque insuficiente de "
                    f"{material.name}."
                )

            unit_cost = material.unit_cost

            useful_quantity = (
                consumed_quantity - waste_quantity
            )

            if useful_quantity > 0:

                MaterialService.consume_material(
                    material=material,
                    quantity=useful_quantity,
                    user=user,
                    reason="Consumo de produção",
                    reference=order.code,
                )

            if waste_quantity > 0:

                MaterialService.register_loss(
                    material=material,
                    quantity=waste_quantity,
                    user=user,
                    reason="Perda durante fabricação",
                    reference=order.code,
                )

            consumption.consumed_quantity = (
                consumed_quantity
            )

            consumption.waste_quantity = waste_quantity

            consumption.unit_cost = unit_cost

            consumption.full_clean()

            consumption.save(
                update_fields=[
                    "consumed_quantity",
                    "waste_quantity",
                    "unit_cost",
                ]
            )

            material_cost += consumption.total_cost

        total_processed = (
            produced_quantity + rejected_quantity
        )

        if labor_cost is None:

            labor_cost = (
                order.bill_of_materials.labor_cost
                * total_processed
            )

        if overhead_cost is None:

            overhead_cost = (
                order.bill_of_materials.overhead_cost
                * total_processed
            )

        labor_cost = MaterialService.validate_cost(
            labor_cost
        )

        overhead_cost = MaterialService.validate_cost(
            overhead_cost
        )

        order.produced_quantity = produced_quantity

        order.rejected_quantity = rejected_quantity

        order.actual_material_cost = cls._round_cost(
            material_cost
        )

        order.actual_labor_cost = cls._round_cost(
            labor_cost
        )

        order.actual_overhead_cost = cls._round_cost(
            overhead_cost
        )

        order.status = ProductionOrder.Status.COMPLETED

        order.completed_at = timezone.now()

        order.completed_by = user

        order.full_clean()
        order.save()

        if produced_quantity > 0:

            InventoryService.add_stock(
                product=order.product,
                quantity=produced_quantity,
                source=StockMovement.Source.PRODUCTION,
                user=user,
                reason="Conclusão de ordem de produção",
                reference=order.code,
            )

        return order

    @classmethod
    @transaction.atomic
    def cancel_order(cls, order, reason=""):

        order = cls._get_locked_order(order)

        if order.status in (
            ProductionOrder.Status.COMPLETED,
            ProductionOrder.Status.CANCELLED,
        ):

            raise InvalidProductionStatusError(
                "Esta ordem não pode ser cancelada."
            )

        if not reason.strip():

            raise ProductionError(
                "Informe o motivo do cancelamento."
            )

        order.status = ProductionOrder.Status.CANCELLED

        order.notes = (
            f"{order.notes}\n"
            f"Cancelamento: {reason.strip()}"
        ).strip()

        order.save(
            update_fields=[
                "status",
                "notes",
                "updated_at",
            ]
        )

        return order

    @staticmethod
    def get_order_history(product):

        return (
            ProductionOrder.objects
            .filter(product=product)
            .select_related(
                "product",
                "bill_of_materials",
                "created_by",
                "completed_by",
            )
            .order_by("-created_at", "-pk")
        )

    @staticmethod
    def get_pending_orders():

        return (
            ProductionOrder.objects
            .filter(
                status__in=[
                    ProductionOrder.Status.DRAFT,
                    ProductionOrder.Status.PLANNED,
                    ProductionOrder.Status.IN_PROGRESS,
                ]
            )
            .select_related("product")
            .order_by("planned_date", "created_at")
        )
    

