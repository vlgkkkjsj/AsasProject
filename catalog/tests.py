from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import translation

from .models import ArtistGroup, Category, Product


User = get_user_model()


class CatalogTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="catalog_test",
            password="TestCatalog123!",
            role="owner"
        )

        permission = Permission.objects.get(
            content_type__app_label="catalog",
            codename="add_idol",
        )

        self.user.user_permissions.add(permission)

        self.client.force_login(self.user)

        self.category = Category.objects.create(
            name="Photocard"
        )

        self.group = ArtistGroup.objects.create(
            name="BTS",
            fandom="ARMY",
        )

    def test_product_form_render(self):

        response = self.client.get(
            reverse("catalog:product_create"),
            secure=True
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertContains(
            response,
            "Salvar produto"
        )

        self.assertContains(
            response,
            "Novo grupo",
            count=1
        )

    def test_create_product(self):

        with translation.override("pt-br"):

            response = self.client.post(
                reverse("catalog:product_create"),
                {
                    "sku": "",
                    "name": "Photocard de teste",
                    "category": self.category.pk,
                    "group": self.group.pk,
                    "cost_price": "1,50",
                    "sale_price": "3,00",
                    "production_type": "handmade",
                    "status": "active",
                },
                secure=True
            )

        self.assertEqual(
            response.status_code,
            302
        )

        product = Product.objects.get(
            name="Photocard de teste"
        )

        self.assertTrue(product.sku)

        self.assertEqual(
            product.group,
            self.group
        )

    def test_create_artist_group(self):

        response = self.client.post(
            reverse("artist_groups:create"),
            {
                "name": "TXT",
                "fandom": "MOA",
                "is_active": "on",
            },
            secure=True
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.assertTrue(
            ArtistGroup.objects.filter(
                name="TXT"
            ).exists()
        )

    def test_edit_artist_group(self):

        response = self.client.post(
            reverse(
                "artist_groups:update",
                args=[self.group.pk]
            ),
            {
                "name": "BTS",
                "fandom": "ARMY",
                "agency": "BIGHIT MUSIC",
                "is_active": "on",
            },
            secure=True
        )

        self.assertEqual(
            response.status_code,
            302
        )

        self.group.refresh_from_db()

        self.assertEqual(
            self.group.agency,
            "BIGHIT MUSIC"
        )

    def test_idol_form_render(self):

        response = self.client.get(
            reverse("idols:create"),
            secure=True
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertContains(
            response,
            "Salvar idol"
        )

    def test_duplicate_group(self):

        response = self.client.post(
            reverse("artist_groups:create"),
            {
                "name": "bts",
                "is_active": "on",
            },
            secure=True
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            ArtistGroup.objects.filter(
                name__iexact="BTS"
            ).count(),
            1
        )