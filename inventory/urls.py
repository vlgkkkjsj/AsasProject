
from django.urls import path

from . import views


app_name = "inventory"


urlpatterns = [
    path(
        "",
        views.stock_list,
        name="stock_list",
    ),
    path(
        "<int:pk>/",
        views.stock_detail,
        name="stock_detail",
    ),
    path(
        "<int:pk>/movimentar/",
        views.stock_movement,
        name="stock_movement",
    ),
    path(
        "<int:pk>/ajustar/",
        views.stock_adjustment,
        name="stock_adjustment",
    ),
    path(
        "<int:pk>/configurar/",
        views.stock_configuration,
        name="stock_configuration",
    ),
]
