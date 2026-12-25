from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import (
    ArtistGroup,
    Category,
    Idol,
)


class Command(BaseCommand):

    help = "Cria dados iniciais de desenvolvimento."

    @transaction.atomic
    def handle(self, *args, **options):

        categories = [
            "Photocards",
            "Chaveiros",
            "Adesivos",
            "Marcadores de página",
            "Posters",
            "Papelaria personalizada",
            "Kits",
            "Outros",
        ]

        for name in categories:

            Category.objects.get_or_create(
                name=name,
            )

        bts, _ = ArtistGroup.objects.get_or_create(
            name="BTS",
            defaults={
                "fandom": "ARMY",
                "agency": "BIGHIT MUSIC",
            },
        )

        members = [
            "RM",
            "Jin",
            "SUGA",
            "j-hope",
            "Jimin",
            "V",
            "Jung Kook",
        ]

        for name in members:

            Idol.objects.get_or_create(
                group=bts,
                name=name,
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Catálogo inicial criado com sucesso!"
            )
        )

        self.stdout.write(
            f"Categorias: {Category.objects.count()}"
        )

        self.stdout.write(
            f"Grupos: {ArtistGroup.objects.count()}"
        )

        self.stdout.write(
            f"Idols: {Idol.objects.count()}"
        )