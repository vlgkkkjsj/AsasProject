from django.db.models.signals import post_save
from django.dispatch import receiver
from catalog.models import Product

from .models import Stock


@receiver(
    post_save,
    sender=Product,
    dispatch_uid="inventory_initialize_stock",
)
def initialize_product_stock(
    sender,
    instance,
    created,
    raw=False,
    using=None,
    **kwargs,
):

    if created and not raw:

        Stock.objects.using(using).get_or_create(
            product=instance,
        )