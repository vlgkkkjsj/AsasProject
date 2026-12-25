from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nome",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Descrição",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativa",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"

    def __str__(self):
        return self.name


class ArtistGroup(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nome",
    )

    fandom = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Fandom",
    )

    agency = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Agência",
    )

    image = models.ImageField(
        upload_to="artists/groups/",
        blank=True,
        null=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Grupo musical"
        verbose_name_plural = "Grupos musicais"

    def __str__(self):
        return self.name


class Idol(models.Model):

    group = models.ForeignKey(
        ArtistGroup,
        on_delete=models.PROTECT,
        related_name="idols",
        null=True,
        blank=True,
    )

    name = models.CharField(
        max_length=100,
        verbose_name="Nome artístico",
    )

    real_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Nome real",
    )

    image = models.ImageField(
        upload_to="artists/idols/",
        blank=True,
        null=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Idol"
        verbose_name_plural = "Idols"

        constraints = [
            models.UniqueConstraint(
                fields=["group", "name"],
                name="unique_idol_per_group",
            ),
        ]

    def __str__(self):

        if self.group:
            return f"{self.name} ({self.group.name})"

        return self.name


class Collection(models.Model):

    name = models.CharField(
        max_length=150,
        verbose_name="Nome",
    )

    group = models.ForeignKey(
        ArtistGroup,
        on_delete=models.PROTECT,
        related_name="collections",
        null=True,
        blank=True,
    )

    description = models.TextField(
        blank=True,
    )

    release_date = models.DateField(
        null=True,
        blank=True,
    )

    image = models.ImageField(
        upload_to="collections/",
        null=True,
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Coleção"
        verbose_name_plural = "Coleções"

    def __str__(self):
        return self.name


class Product(models.Model):

    class ProductionType(models.TextChoices):

        HANDMADE = "handmade", "Produção própria"
        RESALE = "resale", "Revenda"
        CUSTOM = "custom", "Personalizado"

    class Status(models.TextChoices):

        ACTIVE = "active", "Ativo"
        INACTIVE = "inactive", "Inativo"
        DISCONTINUED = "discontinued", "Descontinuado"

    sku = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="SKU",
    )

    name = models.CharField(
        max_length=200,
        verbose_name="Nome",
    )

    description = models.TextField(
        blank=True,
        verbose_name="Descrição",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )

    group = models.ForeignKey(
        ArtistGroup,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
    )

    idol = models.ForeignKey(
        Idol,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
    )

    collection = models.ForeignKey(
        Collection,
        on_delete=models.PROTECT,
        related_name="products",
        null=True,
        blank=True,
    )

    production_type = models.CharField(
        max_length=20,
        choices=ProductionType.choices,
        default=ProductionType.HANDMADE,
    )

    cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[
            MinValueValidator(Decimal("0.00")),
        ],
        verbose_name="Custo unitário",
    )

    sale_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00")),
        ],
        verbose_name="Preço de venda",
    )

    image = models.ImageField(
        upload_to="products/",
        null=True,
        blank=True,
    )

    made_to_order = models.BooleanField(
        default=False,
        verbose_name="Produzido sob encomenda",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = ["name"]

        verbose_name = "Produto"
        verbose_name_plural = "Produtos"

        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["status"]),
            models.Index(fields=["category", "status"]),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(cost_price__gte=0),
                name="product_cost_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(sale_price__gte=0),
                name="product_price_non_negative",
            ),
        ]

    def clean(self):

        errors = {}

        if self.idol_id and self.group_id:

            if self.idol.group_id != self.group_id:

                errors["idol"] = (
                    "O idol não pertence ao grupo selecionado."
                )

        if self.collection_id and self.group_id:

            if (
                self.collection.group_id
                and self.collection.group_id != self.group_id
            ):

                errors["collection"] = (
                    "A coleção não pertence ao grupo selecionado."
                )

        if errors:
            raise ValidationError(errors)

    @property
    def unit_profit(self):

        return self.sale_price - self.cost_price

    @property
    def profit_margin(self):

        if self.sale_price <= 0:
            return Decimal("0.00")

        margin = (
            self.unit_profit / self.sale_price
        ) * Decimal("100")

        return margin.quantize(Decimal("0.01"))

    @property
    def markup(self):

        if self.cost_price <= 0:
            return None

        markup = (
            self.unit_profit / self.cost_price
        ) * Decimal("100")

        return markup.quantize(Decimal("0.01"))

    @property
    def is_active(self):

        return self.status == self.Status.ACTIVE

    def __str__(self):

        return f"{self.sku} - {self.name}"