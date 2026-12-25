from django import forms

from .models import Category


class CategoryForm(forms.ModelForm):

    class Meta:

        model = Category

        fields = [
            "name",
            "description",
            "is_active",
        ]

        widgets = {

            "name": forms.TextInput(
                attrs={
                    "placeholder": "Ex.: Photocards",
                    "class": "form-input",
                    "autocomplete": "off",
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "placeholder": (
                        "Descreva os produtos desta categoria..."
                    ),
                    "rows": 4,
                    "class": "form-input",
                }
            ),

            "is_active": forms.CheckboxInput(
                attrs={
                    "class": "form-checkbox",
                }
            ),
        }

    def clean_name(self):

        name = self.cleaned_data["name"].strip()

        queryset = Category.objects.filter(
            name__iexact=name
        )

        if self.instance.pk:

            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():

            raise forms.ValidationError(
                "Já existe uma categoria com esse nome."
            )

        return name