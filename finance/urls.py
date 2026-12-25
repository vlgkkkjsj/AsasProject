from django.urls import path

from . import views


app_name = "finance"


urlpatterns = [

    path(
        "",
        views.dashboard,
        name="dashboard",
    ),

    path(
        "despesas/nova/",
        views.expense_create,
        name="expense_create",
    ),

    path(
        "despesas/<int:pk>/pagar/",
        views.expense_pay,
        name="expense_pay",
    ),

    path(
        "despesas/<int:pk>/cancelar/",
        views.expense_cancel,
        name="expense_cancel",
    ),

]