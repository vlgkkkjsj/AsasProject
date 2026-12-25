from django.urls import path
from . import views

app_name = "production"

urlpatterns = [
    path("", views.production_dashboard, name="dashboard"),

    path("materiais/", views.material_list, name="material_list"),
    path("materiais/novo/", views.material_create, name="material_create"),
    path("materiais/<int:pk>/", views.material_detail, name="material_detail"),
    path("materiais/<int:pk>/editar/", views.material_update, name="material_update"),
    path("materiais/<int:pk>/movimentar/", views.material_movement, name="material_movement"),
    path("materiais/<int:pk>/ajustar/", views.material_adjustment, name="material_adjustment"),

    path("fichas/", views.bom_list, name="bom_list"),
    path("fichas/nova/", views.bom_create, name="bom_create"),
    path("fichas/<int:pk>/", views.bom_detail, name="bom_detail"),
    path("fichas/<int:pk>/editar/", views.bom_update, name="bom_update"),

    # Ordens de produção
    path("ordens/", views.order_list, name="order_list"),
    path("ordens/nova/", views.order_create, name="order_create"),
    path("ordens/<int:pk>/", views.order_detail, name="order_detail"),
    path("ordens/<int:pk>/planejar/", views.order_plan, name="order_plan"),
    path("ordens/<int:pk>/iniciar/", views.order_start, name="order_start"),
    path("ordens/<int:pk>/concluir/", views.order_complete, name="order_complete"),
    path("ordens/<int:pk>/cancelar/", views.order_cancel, name="order_cancel"),

    path("", views.production_dashboard, name="dashboard"),
]
