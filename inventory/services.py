from django.db import transaction
from django.db.models import F
from .models import Stock,StockMovement
from .exceptions import (
    InvalidQuantityError,
    InsufficientStockError,
    InsufficientReservationError,
    InvalidStockAdjustmentError,
)

class InventoryService:
    @staticmethod
    def validate_quantity(quantity,allow_zero=False):
        minimum = 0 if allow_zero else 1

        if (
            type(quantity) is not int 
            or quantity < minimum
        ):
            raise InvalidQuantityError(
                f"A quantidade deve ser um número"
                f"inteiro maior ou igual a {minimum}."
            )
    @staticmethod
    def get_stock(product):
        stock,_ = Stock.objects.get_or_create(
            product=product,
        )
        return stock
    @staticmethod
    def _get_locked_stock(product):
        stock,_ = Stock.objects.get_or_create(
            product=product,
        )
        return Stock.objects.select_for_update().get(
            pk=stock.pk
        )
    @classmethod
    def get_available_stock(cls,product):
        stock = cls.get_stock(product)
        return stock.available_quantity

    @staticmethod
    def _register_movement(
        stock,
        movement_type,
        quantity,
        quantity_before,
        reserved_before,
        source,
        user=None,
        reason="",
        reference="",
    ):
        return StockMovement.objects.create(

            stock=stock,

            movement_type=movement_type,

            source=source,

            quantity=quantity,

            quantity_before=quantity_before,

            quantity_after=stock.quantity,

            reserved_before=reserved_before,

            reserved_after=stock.reserved_quantity,

            performed_by=user,

            reason=reason,

            reference=reference,
        )
    @classmethod
    @transaction.atomic
    def _apply_movement(
        cls,
        product,
        movement_type,
        quantity,
        source = StockMovement.Source.MANUAL,
        user=None,
        reason="",
        reference="",
    ):
        cls.validate_quantity(quantity)

        if source not in StockMovement.Source.values:
            raise ValueError(
                "Origwm de movimentação inválida."
            )
        stock = cls._get_locked_stock(product)
        quantity_before = stock.quantity
        reserved_before = stock.reserved_quantity
        movement = StockMovement.MovementType
        if movement_type == movement.ENTRY:
            stock.quantity += quantity
        elif movement_type == movement.EXIT:
            if quantity > stock.available_quantity:
                raise InsufficientStockError(
                    f"Estoque insuficiente. "
                    f"Disponível: "
                    f"{stock.available_quantity}."
                )
            stock.quantity -= quantity

        elif movement_type == movement.RESERVATION:
            if quantity > stock.available_quantity:
                raise InsufficientStockError(
                    "Quantidade indisponivel "
                    "para reserva."
                )
            stock.reserved_quantity += quantity
        elif movement_type == movement.RELEASE:
            if quantity > stock.reserved_quantity:
                raise InsufficientReservationError(
                    "A quantidade solicitada supera "
                    "o estoque reservado."
                )
            stock.reserved_quantity -= quantity
        elif movement_type == movement.RESERVED_EXIT:
            if quantity > stock.reserved_quantity:
                raise InsufficientReservationError(
                    "Reserva insuficiente para saída."
                )
            stock.quantity -= quantity
            stock.reserved_quantity -= quantity
        else:
            raise ValueError(
                "Tipo de movimentação inválido."
            )
        stock.save(
            update_fields=[
                "quantity",
                "reserved_quantity",
                "updated_at",
            ]
        )
        return cls._register_movement(
            stock=stock,

            movement_type=movement_type,
            quantity=quantity,
            quantity_before=quantity_before,
            reserved_before=reserved_before,
            source=source,
            user=user,
            reason=reason,
            reference=reference,
        )
    @classmethod
    def add_stock(cls,product,quantity, **kwargs):
        return cls._apply_movement(
            product=product,
            movement_type=(
                StockMovement.MovementType.ENTRY
            ),
            quantity=quantity,
            **kwargs,
        )
    @classmethod
    def remove_stock(cls, product, quantity, **kwargs):

        return cls._apply_movement(

            product=product,

            movement_type=(
                StockMovement.MovementType.EXIT
            ),

            quantity=quantity,

            **kwargs,
        )

    @classmethod
    def reserve_stock(cls, product, quantity, **kwargs):

        return cls._apply_movement(

            product=product,

            movement_type=(
                StockMovement.MovementType.RESERVATION
            ),
            quantity=quantity,
            **kwargs,
        )
    @classmethod
    def release_stock(cls, product, quantity, **kwargs):

        return cls._apply_movement(

            product=product,

            movement_type=(
                StockMovement.MovementType.RELEASE
            ),

            quantity=quantity,

            **kwargs,
        )
    @classmethod
    def consume_reserved_stock(
        cls,
        product,
        quantity,
        **kwargs,
    ):
        return cls._apply_movement(
            product=product,

            movement_type=(
                StockMovement.MovementType.RESERVED_EXIT
            ),

            quantity=quantity,
            **kwargs,
        )
    @classmethod
    @transaction.atomic
    def adjust_stock(
        cls,
        product,
        new_quantity,
        user=None,
        reason="",
        reference="",
    ):

        cls.validate_quantity(
            new_quantity,
            allow_zero=True,
        )

        if not reason.strip():

            raise InvalidStockAdjustmentError(
                "Informe o motivo do ajuste."
            )

        stock = cls._get_locked_stock(product)

        if new_quantity < stock.reserved_quantity:

            raise InvalidStockAdjustmentError(
                "O estoque físico não pode ser "
                "inferior ao estoque reservado."
            )

        quantity_before = stock.quantity

        reserved_before = stock.reserved_quantity

        difference = abs(
            new_quantity - quantity_before
        )

        if difference == 0:

            return None

        stock.quantity = new_quantity

        stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        return cls._register_movement(

            stock=stock,

            movement_type=(
                StockMovement.MovementType.ADJUSTMENT
            ),
            quantity=difference,
            quantity_before=quantity_before,
            reserved_before=reserved_before,
            source=StockMovement.Source.MANUAL,
            user=user,
            reason=reason,
            reference=reference,
        )
    @classmethod
    @transaction.atomic
    def configure_stock(
        cls,
        product,
        minimum_quantity,
        location="",
    ):
        cls.validate_quantity(
            minimum_quantity,
            allow_zero=True,
        )
        stock = cls._get_locked_stock(product)
        stock.minimum_quantity = minimum_quantity
        stock.location = location.strip()
        stock.full_clean()
        stock.save(
            update_fields=[
                "minimum_quantity",
                "location",
                "updated_at",
            ]
        )
        return stock
    @staticmethod
    def get_low_stock_products():
        return Stock.objects.select_related(
            "product",
            "product__category",
        ).annotate(
            available=(
                F("quantity")
                - F("reserved_quantity")
            ),
        ).filter(
            available__lte=F("minimum_quantity"),
            product__status="active",
        )
    @staticmethod
    def get_out_of_stock_products():
        return Stock.objects.select_related(
            "product",
        ).filter(
            quantity=F("reserved_quantity"),
            product__status="active",
        )
    @classmethod
    def get_movement_history(cls, product):
        stock = cls.get_stock(product)
        return stock.movements.select_related(
            "performed_by",
            "stock__product",
        )
