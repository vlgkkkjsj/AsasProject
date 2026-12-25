from django import forms
from django.contrib.auth.forms import AuthenticationForm

class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Uusário",
        widget=forms.TextInput(
            attrs = {
                "class": "form-input",
                "placeholder":"Digite seu usuário",
                "autocomplete": "username",
                "autofocus":True
            }
        ),
    )
    password = forms.CharField(
        label="Senha",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-input",
                "placeholder": "Digite sua senha",
                "autocomplete": "current-password"
            }
        ),
    )