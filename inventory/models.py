
from django.conf import settings
from django.db import models
from django.db.models import F, Q

from catalog.models import Product


class Stock(models.Model):

    product = models.OneToOneField(
        Product,
        on_delete=models.PROTECT,
        related_name="stock",
        verbose_name="Produto",
    )

    quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantidade física",
    )

    reserved_quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantidade reservada",
    )

    minimum_quantity = models.PositiveIntegerField(
        default=0,
        verbose_name="Estoque mínimo",
    )

    location = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Localização",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        verbose_name = "Estoque"
        verbose_name_plural = "Estoques"

        ordering = ["product__name"]

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=0),
                name="stock_quantity_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(reserved_quantity__gte=0),
                name="stock_reserved_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(
                    reserved_quantity__lte=F("quantity")
                ),
                name="stock_reserved_within_quantity",
            ),
        ]

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    @property
    def is_low_stock(self):
        return (
            self.available_quantity
            <= self.minimum_quantity
        )

    @property
    def is_out_of_stock(self):
        return self.available_quantity == 0

    @property
    def stock_status(self):

        if self.is_out_of_stock:
            return "out_of_stock"

        if self.is_low_stock:
            return "low_stock"

        return "available"

    def __str__(self):
        return (
            f"{self.product.name} - "
            f"{self.available_quantity} disponíveis"
        )


class StockMovement(models.Model):

    class MovementType(models.TextChoices):

        ENTRY = "entry", "Entrada"
        EXIT = "exit", "Saída"
        ADJUSTMENT = "adjustment", "Ajuste"
        RESERVATION = "reservation", "Reserva"
        RELEASE = "release", "Liberação"
        RESERVED_EXIT = "reserved_exit", "Saída de reserva"

    class Source(models.TextChoices):

        MANUAL = "manual", "Movimentação manual"
        PURCHASE = "purchase", "Compra"
        PRODUCTION = "production", "Produção"
        SALE = "sale", "Venda"
        ORDER = "order", "Encomenda"
        RETURN = "return", "Devolução"
        LOSS = "loss", "Perda"
        SYSTEM = "system", "Sistema"

    stock = models.ForeignKey(
        Stock,
        on_delete=models.PROTECT,
        related_name="movements",
        verbose_name="Estoque",
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices,
        verbose_name="Tipo de movimentação",
    )

    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.MANUAL,
        verbose_name="Origem",
    )

    quantity = models.PositiveIntegerField(
        verbose_name="Quantidade movimentada",
    )

    quantity_before = models.PositiveIntegerField()

    quantity_after = models.PositiveIntegerField()

    reserved_before = models.PositiveIntegerField(
        default=0,
    )

    reserved_after = models.PositiveIntegerField(
        default=0,
    )

    reason = models.TextField(
        blank=True,
        verbose_name="Motivo",
    )

    reference = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Referência",
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
        verbose_name="Responsável",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Data da movimentação",
    )

    class Meta:

        verbose_name = "Movimentação de estoque"
        verbose_name_plural = "Movimentações de estoque"

        ordering = ["-created_at", "-pk"]

        indexes = [
            models.Index(
                fields=["stock", "-created_at"],
            ),
            models.Index(
                fields=["movement_type", "created_at"],
            ),
            models.Index(
                fields=["source", "reference"],
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="movement_quantity_positive",
            ),
            models.CheckConstraint(
                condition=Q(
                    reserved_before__lte=F("quantity_before")
                ),
                name="movement_valid_before",
            ),
            models.CheckConstraint(
                condition=Q(
                    reserved_after__lte=F("quantity_after")
                ),
                name="movement_valid_after",
            ),
        ]

    def __str__(self):
        return (
            f"{self.stock.product.sku} | "
            f"{self.get_movement_type_display()} | "
            f"{self.quantity}"
        )
