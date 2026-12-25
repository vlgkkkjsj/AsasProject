from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Round
from django.utils import timezone

from catalog.models import Product


ZERO = Decimal("0.00")
CENT = Decimal("0.01")


def sale_code():
    return f"VEN-{uuid4().hex[:16].upper()}"


def order_code():
    return f"ENC-{uuid4().hex[:16].upper()}"


def refund_code():
    return f"EST-{uuid4().hex[:16].upper()}"


def money_field(**kwargs):
    return models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
        **kwargs,
    )


class Sale(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Rascunho"
        PENDING = "pending", "Pendente"
        COMPLETED = "completed", "Concluída"
        CANCELLED = "cancelled", "Cancelada"
        PARTIALLY_REFUNDED = (
            "partially_refunded",
            "Parcialmente reembolsada"
        )
        REFUNDED = "refunded", "Reembolsada"

    class Channel(models.TextChoices):
        POS = "pos", "Venda presencial"
        FAIR = "fair", "Feira"
        INSTAGRAM = "instagram", "Instagram"
        WHATSAPP = "whatsapp", "WhatsApp"
        ORDER = "order", "Encomenda"
        OTHER = "other", "Outro"

    code = models.CharField(
        default=sale_code,
        max_length=50,
        unique=True,
        editable=False,
        verbose_name="Código da venda",
    )
    idempotency_key = models.UUIDField(
        default=uuid4,
        unique=True,
        editable=False
    )
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="commerce_sales",
        verbose_name="Responsável",
    )
    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        default=Channel.POS,
        verbose_name="Canal de venda",
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name="Situação",
    )
    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
        verbose_name="Subtotal",
    )
    discount_amount = money_field(verbose_name="Desconto")
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
        verbose_name="Valor total",
    )
    total_cost = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
        verbose_name="Custo total",
    )
    notes = models.TextField(
        blank=True,
        verbose_name="Observações",
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Data da conclusão",
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cancelled_commerce_sales",
        null=True,
        blank=True,
    )
    cancellation_reason = models.TextField(
        blank=True,
        verbose_name="Motivo do cancelamento",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Venda"
        verbose_name_plural = "Vendas"
        ordering = ["-created_at", "-pk"]

        indexes = [
            models.Index(
                fields=["status", "-created_at"]
            ),
            models.Index(
                fields=["channel", "-created_at"]
            ),
            models.Index(
                fields=["operator", "-created_at"]
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(subtotal__gte=0),
                name="sale_subtotal_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(discount_amount__gte=0),
                name="sale_discount_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(
                    discount_amount__lte=F("subtotal")
                ),
                name="sale_discount_within_subtotal",
            ),
            models.CheckConstraint(
                condition=Q(total_amount__gte=0),
                name="sale_total_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(total_cost__gte=0),
                name="sale_cost_non_negative",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.subtotal is not None
            and self.discount_amount is not None
            and self.total_amount is not None
        ):
            if self.discount_amount > self.subtotal:
                raise ValidationError({
                    "discount_amount":
                    "O desconto não pode superar o subtotal."
                })

            expected_total = (
                self.subtotal - self.discount_amount
            )

            if self.total_amount != expected_total:
                raise ValidationError({
                    "total_amount":
                    "O valor total da venda está incorreto."
                })

    @property
    def gross_profit(self):
        return self.total_amount - self.total_cost

    @property
    def profit_margin(self):
        if self.total_amount <= ZERO:
            return ZERO
        return (
            self.gross_profit / self.total_amount * Decimal("100")
        ).quantize(CENT)

    @property
    def is_completed(self):
        return self.status == self.Status.COMPLETED

    @property
    def is_cancelled(self):
        return self.status == self.Status.CANCELLED

    def __str__(self):
        return f"{self.code} - R$ {self.total_amount}"


class SaleItem(models.Model):
    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        related_name="items",
        verbose_name="Venda",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="sale_items",
        verbose_name="Produto",
    )
    product_name = models.CharField(
        max_length=255,
    )
    product_sku = models.CharField(
        max_length=150,
    )
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )
    unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(ZERO)],
    )
    unit_cost = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(ZERO)],
    )
    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(ZERO)],
    )
    discount_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
    )
    allocated_sale_discount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
        validators=[MinValueValidator(ZERO)],
        verbose_name="Desconto geral distribuído",
    )
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(ZERO)],
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        verbose_name = "Item da venda"
        verbose_name_plural = "Itens da venda"

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="sale_item_positive_quantity",
            ),
            models.UniqueConstraint(
                fields=["sale", "product"],
                name="unique_sale_product",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="sale_item_valid_price",
            ),
            models.CheckConstraint(
                condition=Q(unit_cost__gte=0),
                name="sale_item_valid_cost",
            ),
            models.CheckConstraint(
                condition=Q(total_amount__gte=0),
                name="sale_item_valid_total",
            ),
            models.CheckConstraint(
                condition=Q(
                    discount_amount__gte=0,
                    allocated_sale_discount__gte=0,
                    subtotal__gte=0,
                ),
                name="sale_item_valid_discounts",
            ),
            models.CheckConstraint(
                condition=Q(
                    allocated_sale_discount__lte=Round(
                        F("subtotal") - F("discount_amount"), 2
                    )
                ),
                name="sale_item_discount_limit",
            ),
        ]

    def clean(self):
        super().clean()

        values = (
            self.quantity,
            self.unit_price,
            self.subtotal,
            self.discount_amount,
            self.allocated_sale_discount,
            self.total_amount,
        )

        if any(value is None for value in values):
            return

        if self.subtotal != self.quantity * self.unit_price:
            raise ValidationError(
                "Subtotal do item incorreto."
            )

        if self.total_amount != (
            self.subtotal - self.discount_amount - self.allocated_sale_discount
        ):
            raise ValidationError(
                "Valor final do item incorreto."
            )

    @property
    def net_amount(self):
        # O total do item já inclui os dois descontos.
        return self.total_amount

    @property
    def total_cost(self):
        return self.unit_cost * self.quantity

    @property
    def gross_profit(self):
        return self.net_amount - self.total_cost

    def __str__(self):
        return (
            f"{self.quantity}x "
            f"{self.product_name}"
        )

class StockReservation(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "active", "Ativa"
        RELEASED = "released", "Liberada"
        CONSUMED = "consumed", "Consumida"

    sale_item = models.OneToOneField(
        SaleItem,
        on_delete=models.PROTECT,
        related_name="stock_reservation",
        verbose_name="Item da venda",
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Quantidade reservada",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="Situação",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    closed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Reserva de estoque"
        verbose_name_plural = "Reservas de estoque"

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="commerce_positive_reservation",
            ),
        ]

    def __str__(self):
        return (
            f"{self.sale_item.product_name} - "
            f"{self.quantity} - "
            f"{self.get_status_display()}"
        )

class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Dinheiro"
        PIX = "pix", "Pix"
        DEBIT = "debit", "Cartão de débito"
        CREDIT = "credit", "Cartão de crédito"
        TRANSFER = "transfer", "Transferência"
        OTHER = "other", "Outro"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        CONFIRMED = "confirmed", "Confirmado"
        CANCELLED = "cancelled", "Cancelado"
        PARTIALLY_REFUNDED = (
            "partially_refunded",
            "Parcialmente reembolsado"
        )
        REFUNDED = "refunded", "Reembolsado"

    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    request_key = models.UUIDField(
        default=uuid4,
        unique=True,
        editable=False,
    )

    method = models.CharField(
        max_length=20,
        choices=Method.choices,
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(CENT)],
    )

    received_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
    )

    change_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
    )

    fee_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
    )

    refunded_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=ZERO,
    )

    installments = models.PositiveIntegerField(
        default=1,
    )

    transaction_reference = models.CharField(
        max_length=150,
        blank=True,
    )

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="commerce_payments",
    )

    confirmed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    notes = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Pagamento"
        verbose_name_plural = "Pagamentos"

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["status", "confirmed_at"]
            ),
            models.Index(
                fields=["method", "confirmed_at"]
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="payment_positive_amount",
            ),
            models.CheckConstraint(
                condition=Q(
                    received_amount__gte=0,
                    change_amount__gte=0,
                    fee_amount__gte=0,
                    refunded_amount__gte=0,
                ),
                name="payment_non_negative_values",
            ),
            models.CheckConstraint(
                condition=Q(
                    refunded_amount__lte=F("amount")
                ),
                name="payment_refund_limit",
            ),
            models.CheckConstraint(
                condition=Q(
                    fee_amount__lte=F("amount")
                ),
                name="payment_fee_limit",
            ),
            models.CheckConstraint(
                condition=Q(installments__gte=1),
                name="payment_valid_installments",
            ),
            models.CheckConstraint(
                condition=(
                    Q(method="credit")
                    | Q(installments=1)
                ),
                name="payment_credit_installments",
            ),
            models.CheckConstraint(
                condition=(
                    Q(method="cash")
                    | Q(change_amount=0)
                ),
                name="payment_cash_change_only",
            ),
        ]

    def clean(self):
        super().clean()

        if self.status not in (
            self.Status.CONFIRMED,
            self.Status.PARTIALLY_REFUNDED,
            self.Status.REFUNDED,
        ):
            return

        if not self.confirmed_at:
            raise ValidationError(
                "Informe a data de confirmação."
            )

        if (
            self.amount is None
            or self.received_amount is None
        ):
            return

        if self.method == self.Method.CASH:
            if self.received_amount < self.amount:
                raise ValidationError(
                    "Valor recebido insuficiente."
                )

            expected_change = (
                self.received_amount - self.amount
            )

            if self.change_amount != expected_change:
                raise ValidationError(
                    "O troco informado está incorreto."
                )

        elif self.received_amount != self.amount:
            raise ValidationError(
                "O valor recebido deve corresponder "
                "ao valor do pagamento."
            )

    @property
    def net_amount(self):
        return self.remaining_amount - self.fee_amount

    @property
    def remaining_amount(self):
        return self.amount - self.refunded_amount

    def __str__(self):
        return (
            f"{self.get_method_display()} - "
            f"R$ {self.amount}"
        )


class Order(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Rascunho"
        CONFIRMED = "confirmed", "Confirmada"
        IN_PRODUCTION = "in_production", "Em produção"
        READY = "ready", "Pronta para retirada"
        DELIVERED = "delivered", "Entregue"
        CANCELLED = "cancelled", "Cancelada"

    code = models.CharField(
        default=order_code,
        max_length=50,
        unique=True,
        editable=False,
    )

    sale = models.OneToOneField(
        Sale,
        on_delete=models.PROTECT,
        related_name="order",
        null=True,
        blank=True,
    )

    customer_name = models.CharField(
        max_length=150,
        verbose_name="Nome do cliente",
    )

    customer_phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="WhatsApp",
    )

    customer_instagram = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Instagram",
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    delivery_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Previsão de entrega",
    )

    customization = models.TextField(
        blank=True,
        verbose_name="Personalização geral",
    )

    delivery_location = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Local de entrega",
    )

    notes = models.TextField(
        blank=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="commerce_orders",
    )

    confirmed_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    cancellation_reason = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Encomenda"
        verbose_name_plural = "Encomendas"

        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["status", "delivery_date"]
            ),
        ]

    @property
    def is_overdue(self):
        if not self.delivery_date:
            return False

        return (
            self.delivery_date < timezone.localdate()
            and self.status not in (
                self.Status.DELIVERED,
                self.Status.CANCELLED,
            )
        )

    @property
    def total_amount(self):
        if self.sale_id:
            return self.sale.total_amount

        if not self.pk:
            return ZERO

        return sum(
            (
                item.total_amount
                for item in self.items.all()
            ),
            ZERO,
        )

    def __str__(self):
        return f"{self.code} - {self.customer_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name="items",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="order_items",
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )

    unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(ZERO)],
    )

    customization = models.TextField(
        blank=True,
        verbose_name="Personalização",
    )

    requires_production = models.BooleanField(
        default=False,
        verbose_name="Necessita produção",
    )

    production_order = models.ForeignKey(
        "production.ProductionOrder",
        on_delete=models.PROTECT,
        related_name="commerce_items",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Item da encomenda"
        verbose_name_plural = "Itens da encomenda"

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="order_item_positive_quantity",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="order_item_valid_price",
            ),
        ]

    @property
    def total_amount(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.quantity}x {self.product.name}"


class Refund(models.Model):
    class Kind(models.TextChoices):
        RETURN = "return", "Devolução de produto"
        CANCELLATION = "cancellation", "Cancelamento"

    code = models.CharField(
        max_length=50,
        default=refund_code,
        unique=True,
        editable=False,
    )
    request_key = models.UUIDField(
        default=uuid4,
        unique=True,
        editable=False,
    )
    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        related_name="refunds",
    )
    kind = models.CharField(
        max_length=20,
        choices=Kind.choices,
    )
    total_amount = money_field()
    reason = models.TextField()
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="performed_refunds",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Estorno"
        verbose_name_plural = "Estornos"
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_amount__gte=0),
                name="refund_non_negative_total",
            ),
        ]

    def __str__(self):
        return self.code


class RefundItem(models.Model):
    refund = models.ForeignKey(
        "Refund",
        on_delete=models.PROTECT,
        related_name="items",
    )

    sale_item = models.ForeignKey(
        SaleItem,
        on_delete=models.PROTECT,
        related_name="refund_items",
    )

    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(ZERO)],
    )

    restored_cost = money_field(verbose_name="Custo recuperado")

    return_to_stock = models.BooleanField(
        default=True,
        verbose_name="Retornar ao estoque",
    )

    class Meta:
        verbose_name = "Item reembolsado"
        verbose_name_plural = "Itens reembolsados"

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="refund_item_positive_quantity",
            ),
            models.CheckConstraint(
                condition=Q(amount__gte=0, restored_cost__gte=0),
                name="refund_item_valid_amount",
            ),
            models.UniqueConstraint(
                fields=["refund", "sale_item"],
                name="unique_refund_sale_item",
            ),
        ]

    def clean(self):
        super().clean()

        if self.refund_id and self.sale_item_id:
            if self.refund.sale_id != self.sale_item.sale_id:
                raise ValidationError(
                    "O item não pertence à venda informada."
                )

    def __str__(self):
        return (
            f"{self.quantity}x "
            f"{self.sale_item.product_name}"
        )


class RefundPayment(models.Model):

    refund = models.ForeignKey(
        Refund,
        on_delete=models.PROTECT,
        related_name="payment_allocations",
    )

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="refund_allocations",
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(CENT)],
    )

    class Meta:

        verbose_name = "Pagamento reembolsado"

        verbose_name_plural = "Pagamentos reembolsados"

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="refund_payment_positive_amount",
            ),
            models.UniqueConstraint(
                fields=["refund", "payment"],
                name="unique_refund_payment",
            ),
        ]

    def clean(self):

        super().clean()

        if self.refund_id and self.payment_id:

            if self.refund.sale_id != self.payment.sale_id:

                raise ValidationError(
                    "Pagamento incompatível com a venda."
                )

    def __str__(self):

        return (
            f"{self.refund.code} - "
            f"R$ {self.amount}"
        )