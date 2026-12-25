from django.urls import path

from . import views


app_name = "catalog"


urlpatterns = [

    path(
        "",
        views.product_list,
        name="product_list",
    ),

    path(
        "novo/",
        views.product_create,
        name="product_create",
    ),

    path(
        "<int:pk>/",
        views.product_detail,
        name="product_detail",
    ),

    path(
        "<int:pk>/editar/",
        views.product_update,
        name="product_update",
    ),

    path(
        "<int:pk>/desativar/",
        views.product_deactivate,
        name="product_deactivate",
    ),

]