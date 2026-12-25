from uuid import uuid4

from django.db import transaction

from .models import Product


def generate_sku():

    return f"AP-{uuid4().hex[:12].upper()}"


@transaction.atomic
def save_product(form):

    product = form.save(commit=False)

    if not product.sku:

        product.sku = generate_sku()

    product.full_clean()

    product.save()

    form.save_m2m()

    return product


@transaction.atomic
def deactivate_product(product):

    product.status = Product.Status.INACTIVE

    product.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return product