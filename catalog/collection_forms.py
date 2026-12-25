from django import forms
from django.db.models import Q
from django.core.files.uploadedfile import UploadedFile

from .models import Collection, ArtistGroup


class CollectionForm(forms.ModelForm):

    class Meta:

        model = Collection

        fields = [
            "name",
            "group",
            "description",
            "release_date",
            "image",
            "is_active",
        ]

        labels = {
            "name": "Nome da coleção",
            "group": "Grupo musical",
            "description": "Descrição",
            "release_date": "Data de lançamento",
            "image": "Fotografia da coleção",
            "is_active": "Coleção ativa",
        }

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "placeholder": "Ex.: Born to Shine",
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Descreva a coleção...",
                }
            ),

            "release_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date"},
            ),

            "image": forms.ClearableFileInput(
                attrs={"accept": "image/*"},
            ),
        }

        help_texts = {
            "group": "Opcional para coleções independentes.",
            "image": "Selecione uma fotografia de até 5 MB.",
            "is_active": (
                "Permite utilizar a coleção "
                "em novos produtos."
            ),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        group_filter = Q(is_active=True)

        if self.instance.pk and self.instance.group_id:

            group_filter |= Q(
                pk=self.instance.group_id
            )

        self.fields["group"].queryset = (
            ArtistGroup.objects.filter(
                group_filter
            ).order_by("name")
        )

        self.fields["group"].empty_label = (
            "Selecione um grupo musical"
        )

        for field in self.fields.values():

            if isinstance(
                field.widget,
                forms.CheckboxInput
            ):

                field.widget.attrs["class"] = (
                    "form-checkbox"
                )

            else:

                field.widget.attrs["class"] = (
                    "form-input"
                )

    def clean(self):

        cleaned_data = super().clean()

        name = cleaned_data.get("name")
        group = cleaned_data.get("group")

        if name and "group" in cleaned_data:

            queryset = Collection.objects.filter(
                name__iexact=name.strip(),
                group=group,
            )

            if self.instance.pk:

                queryset = queryset.exclude(
                    pk=self.instance.pk
                )

            if queryset.exists():

                self.add_error(
                    "name",
                    "Esta coleção já está cadastrada."
                )

        if self.instance.pk and group:

            incompatible_products = (
                self.instance.products
                .filter(group__isnull=False)
                .exclude(group=group)
                .exists()
            )

            if incompatible_products:

                self.add_error(
                    "group",
                    "Existem produtos associados a outro grupo musical."
                )

        return cleaned_data

    def clean(self):
    
        cleaned_data = super().clean()
    
        name = cleaned_data.get("name")
        group = cleaned_data.get("group")
    
        # VALIDACAO DE DUPLICIDADE
    
        if name and "group" in cleaned_data:
        
            normalized_name = (
                name.strip().casefold()
            )
    
            queryset = Collection.objects.filter(
                group=group
            )
    
            if self.instance.pk:
            
                queryset = queryset.exclude(
                    pk=self.instance.pk
                )
    
            existing_names = queryset.values_list(
                "name",
                flat=True
            )
    
            duplicate_exists = any(
            
                existing_name.strip().casefold()
                == normalized_name
    
                for existing_name in existing_names
    
            )
    
            if duplicate_exists:
            
                self.add_error(
                    "name",
                    "Esta coleção já está cadastrada."
                )
    
        # VALIDACAO DOS PRODUTOS ASSOCIADOS
    
        if self.instance.pk and group:
        
            incompatible_products = (
                self.instance.products
                .filter(group__isnull=False)
                .exclude(group=group)
                .exists()
            )
    
            if incompatible_products:
            
                self.add_error(
                    "group",
                    "Existem produtos associados "
                    "a outro grupo musical."
                )
    
        return cleaned_data

    def clean_image(self):

        image = self.cleaned_data.get("image")

        if isinstance(image, UploadedFile):

            if image.size > 5 * 1024 * 1024:

                raise forms.ValidationError(
                    "A fotografia deve possuir até 5 MB."
                )

        return image