from django.urls import path

from . import idol_views as views


app_name = "idols"


urlpatterns = [

    path(
        "",
        views.idol_list,
        name="list",
    ),

    path(
        "novo/",
        views.idol_create,
        name="create",
    ),

    path(
        "<int:pk>/editar/",
        views.idol_update,
        name="update",
    ),

    path(
        "<int:pk>/status/",
        views.idol_toggle,
        name="toggle",
    ),

    path(
        "<int:pk>/excluir/",
        views.idol_delete,
        name="delete",
    ),

]