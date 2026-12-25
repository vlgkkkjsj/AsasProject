from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import translation

from .models import (
    ArtistGroup,
    Category,
    Collection,
    Product,
)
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
class CollectionTests(TestCase):

    def setUp(self):

        self.user = get_user_model().objects.create_user(
            username="collection_owner",
            password="test-password",
            role="owner",
        )

        self.client.force_login(self.user)

        self.group = ArtistGroup.objects.create(
            name="BTS",
            is_active=True,
        )

        self.collection = Collection.objects.create(
            name="Coleção especial",
            group=self.group,
            is_active=True,
        )

    def test_collection_list(self):

        response = self.client.get(
            reverse("collections:list"),
            secure=True,
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Coleção especial",
        )

    def test_collection_form(self):

        response = self.client.get(
            reverse("collections:create"),
            secure=True,
        )

        self.assertEqual(response.status_code, 200)

    def test_create_collection(self):

        response = self.client.post(
            reverse("collections:create"),
            {
                "name": "Golden",
                "group": self.group.pk,
                "is_active": "on",
            },
            secure=True,
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Collection.objects.filter(
                name="Golden"
            ).exists()
        )

    def test_update_collection(self):

        response = self.client.post(
            reverse(
                "collections:update",
                args=[self.collection.pk],
            ),
            {
                "name": "Edição limitada",
                "group": self.group.pk,
                "is_active": "on",
            },
            secure=True,
        )

        self.assertEqual(response.status_code, 302)

        self.collection.refresh_from_db()

        self.assertEqual(
            self.collection.name,
            "Edição limitada",
        )

    def test_toggle_collection(self):

        response = self.client.post(
            reverse(
                "collections:toggle",
                args=[self.collection.pk],
            ),
            secure=True,
        )

        self.assertEqual(response.status_code, 302)

        self.collection.refresh_from_db()

        self.assertFalse(
            self.collection.is_active
        )

    def test_duplicate_collection(self):

        response = self.client.post(
            reverse("collections:create"),
            {
                "name": "COLEÇÃO ESPECIAL",
                "group": self.group.pk,
                "is_active": "on",
            },
            secure=True,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Collection.objects.count(),
            1,
        )