from django.urls import path

from . import collection_views as views


app_name = "collections"


urlpatterns = [

    path(
        "",
        views.collection_list,
        name="list",
    ),

    path(
        "novo/",
        views.collection_form,
        name="create",
    ),

    path(
        "<int:pk>/editar/",
        views.collection_form,
        name="update",
    ),

    path(
        "<int:pk>/status/",
        views.collection_toggle,
        name="toggle",
    ),

]