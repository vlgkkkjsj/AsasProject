from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Expense(models.Model):

    class Status(models.TextChoices):

        OPEN = "open", "Em aberto"

        PAID = "paid", "Paga"

        CANCELLED = "cancelled", "Cancelada"

    class Category(models.TextChoices):

        MATERIAL = "material", "Matérias-primas"

        PACKAGING = "packaging", "Embalagens"

        FAIR = "fair", "Feiras e eventos"

        SHIPPING = "shipping", "Frete"

        TRANSPORT = "transport", "Transporte"

        EQUIPMENT = "equipment", "Equipamentos"

        MARKETING = "marketing", "Marketing"

        MAINTENANCE = "maintenance", "Manutenção"

        OTHER = "other", "Outras despesas"

    request_key = models.UUIDField(
        default=uuid4,
        unique=True,
        editable=False,
    )

    description = models.CharField(
        max_length=160,
        verbose_name="Descrição",
    )

    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        verbose_name="Categoria",
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[
            MinValueValidator(
                Decimal("0.01")
            )
        ],
        verbose_name="Valor",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )

    due_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Vencimento",
    )

    notes = models.TextField(
        blank=True,
        verbose_name="Observações",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="asas_expenses",
    )

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="asas_expense_changes",
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    cancellation_reason = models.CharField(
        max_length=255,
        blank=True,
    )

    class Meta:

        verbose_name = "Despesa"

        verbose_name_plural = "Despesas"

        ordering = [
            "-created_at",
            "-pk",
        ]

        indexes = [

            models.Index(
                fields=[
                    "status",
                    "due_date",
                ]
            ),

            models.Index(
                fields=[
                    "category",
                    "created_at",
                ]
            ),

        ]

        constraints = [

            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="expense_positive_amount",
            ),

            models.CheckConstraint(
                condition=(
                    Q(
                        status="open",
                        paid_at=None,
                        cancelled_at=None,
                    )
                    | Q(
                        status="paid",
                        paid_at__isnull=False,
                        cancelled_at=None,
                    )
                    | Q(
                        status="cancelled",
                        paid_at=None,
                        cancelled_at__isnull=False,
                    )
                ),
                name="expense_valid_dates",
            ),

        ]

    @property
    def is_overdue(self):

        from django.utils import timezone

        return bool(
            self.due_date
            and self.due_date < timezone.localdate()
            and self.status == self.Status.OPEN
        )

    def __str__(self):

        return (
            f"{self.description} "
            f"— R$ {self.amount}"
        )