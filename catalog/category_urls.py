from django.urls import path

from . import category_views as views


app_name = "categories"


urlpatterns = [

    path(
        "",
        views.category_list,
        name="list",
    ),

    path(
        "nova/",
        views.category_create,
        name="create",
    ),

    path(
        "<int:pk>/editar/",
        views.category_update,
        name="update",
    ),

    path(
        "<int:pk>/status/",
        views.category_toggle,
        name="toggle",
    ),

    path(
        "<int:pk>/excluir/",
        views.category_delete,
        name="delete",
    ),

]