from django import forms
from django.core.files.uploadedfile import UploadedFile

from .models import ArtistGroup


class ArtistGroupForm(forms.ModelForm):

    class Meta:

        model = ArtistGroup

        fields = [
            "name",
            "fandom",
            "agency",
            "image",
            "is_active",
        ]

        labels = {
            "name": "Nome do grupo",
            "fandom": "Fandom",
            "agency": "Agência",
            "image": "Fotografia",
            "is_active": "Grupo ativo",
        }

        widgets = {

            "name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Ex.: BTS",
                }
            ),

            "fandom": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Ex.: ARMY",
                }
            ),

            "agency": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Ex.: BIGHIT MUSIC",
                }
            ),

            "image": forms.ClearableFileInput(
                attrs={
                    "class": "form-input",
                    "accept": "image/*",
                }
            ),

            "is_active": forms.CheckboxInput(
                attrs={
                    "class": "form-checkbox",
                }
            ),
        }

        help_texts = {
            "image": "Fotografia de até 5 MB.",
        }

    def clean_name(self):

        name = self.cleaned_data["name"].strip()

        if not name:

            raise forms.ValidationError(
                "Informe o nome do grupo."
            )

        queryset = ArtistGroup.objects.filter(
            name__iexact=name
        )

        if self.instance.pk:

            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():

            raise forms.ValidationError(
                "Este grupo musical já está cadastrado."
            )

        return name

    def clean_image(self):

        image = self.cleaned_data.get("image")

        if isinstance(image, UploadedFile):

            if image.size > 5 * 1024 * 1024:

                raise forms.ValidationError(
                    "A fotografia deve possuir até 5 MB."
                )

        return image