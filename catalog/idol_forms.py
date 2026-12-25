from django import forms
from django.core.files.uploadedfile import UploadedFile
from .models import Idol, ArtistGroup
from django.db.models import Q

class IdolForm(forms.ModelForm):

    class Meta:

        model = Idol

        fields = [
            "name",
            "real_name",
            "group",
            "image",
            "is_active",
        ]

        widgets = {

            "name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Ex.: Jungkook",
                }
            ),

            "real_name": forms.TextInput(
                attrs={
                    "class": "form-input",
                    "placeholder": "Ex.: Jeon Jung-kook",
                }
            ),

            "group": forms.Select(
                attrs={
                    "class": "form-input",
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

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["group"].queryset = (
            ArtistGroup.objects.filter(
                is_active=True
            ).order_by("name")
        )

        self.fields["group"].empty_label = (
            "Selecione um grupo musical"
        )

        if self.instance.pk and self.instance.group_id:

            self.fields["group"].queryset = (
                ArtistGroup.objects.filter(
                        Q(is_active=True)
                        | Q(pk=self.instance.group_id)
                ).order_by("name")
            )
    def clean_image(self):
    
        image = self.cleaned_data.get("image")
    
        if isinstance(image, UploadedFile):
        
            if image.size > 5 * 1024 * 1024:
            
                raise forms.ValidationError(
                    "A imagem deve possuir até 5 MB."
                )
    
        return image

    def clean(self):

        cleaned_data = super().clean()

        name = cleaned_data.get("name")
        group = cleaned_data.get("group")

        if name:

            name = name.strip()

            queryset = Idol.objects.filter(
                name__iexact=name,
                group=group,
            )

            if self.instance.pk:

                queryset = queryset.exclude(
                    pk=self.instance.pk
                )

            if queryset.exists():

                self.add_error(
                    "name",
                    "Este idol já está cadastrado neste grupo.",
                )

            cleaned_data["name"] = name

        return cleaned_data