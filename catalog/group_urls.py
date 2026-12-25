from django.urls import path

from . import group_views as views


app_name = "artist_groups"


urlpatterns = [

    path(
        "",
        views.group_list,
        name="list"
    ),

    path(
        "novo/",
        views.group_form,
        name="create"
    ),

    path(
        "<int:pk>/editar/",
        views.group_form,
        name="update"
    ),

    path(
        "<int:pk>/status/",
        views.group_toggle,
        name="toggle"
    ),
]