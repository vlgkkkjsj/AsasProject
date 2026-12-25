from django.urls import path

from .views import AsasLoginView, AsasLogoutView


app_name = "accounts"

urlpatterns = [
    path("login/", AsasLoginView.as_view(), name="login"),
    path("logout/", AsasLogoutView.as_view(), name="logout"),
]