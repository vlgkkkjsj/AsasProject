from django.urls import path

from . import views


app_name = "commerce"


urlpatterns = [

    path(
        "",
        views.sale_list,
        name="sale_list",
    ),

    path(
        "nova/",
        views.sale_create,
        name="sale_create",
    ),

    path(
        "vendas/<int:pk>/",
        views.sale_detail,
        name="sale_detail",
    ),

    path(
        "vendas/<int:pk>/acao/",
        views.sale_action,
        name="sale_action",
    ),

    path(
        "vendas/<int:pk>/pdf/",
        views.sale_pdf,
        name="sale_pdf",
    ),

    path(
        "encomendas/",
        views.order_list,
        name="order_list",
    ),

    path(
        "encomendas/nova/",
        views.order_create,
        name="order_create",
    ),

]