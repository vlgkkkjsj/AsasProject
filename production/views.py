from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.shortcuts import render,redirect,get_object_or_404
from django.views.decorators.http import require_POST
from accounts.decorators import role_required
from inventory.exceptions import InventoryError
from .models import (
    RawMaterial, MaterialMovement, BillOfMaterials,
    ProductionOrder,
)

from .services import (
    MaterialService, BillOfMaterialsService,
    ProductionService,
)

from .exceptions import ProductionError

from .forms import (
    RawMaterialForm, MaterialMovementForm,
    MaterialAdjustmentForm, BillOfMaterialsForm,
    BillOfMaterialsItemFormSet, ProductionOrderForm,
    ProductionCompletionForm, ProductionConsumptionFormSet,
    ProductionCancellationForm,
)

def production_context(title, **kwargs):
    return{
        "page_title":title,
        "active_page": "production",
        **kwargs,
    }

def paginate(request,queryset, per_page=15):
    return Paginator(queryset, per_page).get_page(
        request.GET.get("page")
    )
def render_form(request, form, title, back_url, **kwargs):
    return render(
        request,
        "production/form.html",
        production_context(
            title,
            form=form,
            back_url=back_url,
            **kwargs,
        ),
    )
@role_required("owner","manager")
def production_dashboard(request):
    materials = RawMaterial.objects.filter(is_active=True)
    orders = ProductionOrder.objects.all()

    stats = {
        "materials": materials.count(),
        "inventory_value": MaterialService.get_inventory_value(),
        "low_stock": MaterialService.get_low_stock_materials().count(),
        "out_of_stock": MaterialService.get_out_of_stock_materials().count(),
        "active_boms": BillOfMaterials.objects.filter(is_active=True).count(),
        "pending_orders": ProductionService.get_pending_orders().count(),
        "completed_orders": orders.filter(
            status=ProductionOrder.Status.COMPLETED
        ).count(),
    }
    return render(
        request,
        "production/dashboard.html",
        production_context(
            "Produção",
            stats=stats,
            recent_orders=orders.select_related("product")[:5],
            low_stock_materials=MaterialService.get_low_stock_materials()[:5],
        ),
    )

@role_required("owner", "manager")
def material_adjustment(request, pk):
    material = get_object_or_404(RawMaterial, pk=pk)

    form = MaterialAdjustmentForm(
        request.POST if request.method == "POST" else None,
        initial={"new_quantity": material.quantity},
    )

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data

        try:
            MaterialService.adjust_material(
                material,
                data["new_quantity"],
                reason=data["reason"],
                reference=data["reference"],
                user=request.user,
            )

            messages.success(request, "Estoque ajustado.")
            return redirect("production:material_detail", pk=pk)

        except (ProductionError, ValidationError) as exc:
            form.add_error(None, str(exc))

    return render_form(
        request, form, "Ajustar matéria-prima",
        "production:material_list", material=material,
    )

@role_required("owner","manager")
def material_list(request):
    materials = RawMaterial.objects.all()
    search = request.GET.get("q","").strip()

    if search:
        materials = materials.filter(
            Q(name__icontains=search)
            | Q(code__icontains=search)
            | Q(supplier__icontains=search)           
        )
    return render(
        request,
        "production/material_list.html",
        production_context(
            "Matérias-primas",
            page_obj=paginate(request, materials),
            search=search,
        ),
    )


@role_required("owner", "manager")
def material_detail(request, pk):
    material = get_object_or_404(RawMaterial, pk=pk)
    movements = MaterialService.get_movement_history(material)

    return render(
        request,
        "production/material_detail.html",
        production_context(
            material.name,
            material=material,
            page_obj=paginate(request, movements, 20),
        ),
    )

def handle_material_form(request,material=None):
    form = RawMaterialForm(
        request.POST if request.method == "POST" else None,
        instance = material,
    )
    if material and material.movements.exists():
        form.fields["unit"].disabled=True

    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                material = form.save()

                messages.success(request, "Material salvo com sucesso.")
                return redirect("production:material_detail",pk=material.pk)
        except IntegrityError:
            form.add_error(None, "Não foi possível salvar o material.")

    return render_form(
        request, form, "Cadastro de matéria-prima",
        "production:material_list",
    )
@role_required("owner","manager")
def material_create(request):
    return handle_material_form(request)

@role_required("owner","manager")
def material_update(request,pk):
    material = get_object_or_404(RawMaterial, pk=pk)
    return handle_material_form(request,material)

@role_required("owner", "manager")
def material_movement(request, pk):
    material = get_object_or_404(RawMaterial, pk=pk)
    form = MaterialMovementForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data

        kwargs = {
            "user": request.user,
            "reason": data["reason"],
            "reference": data["reference"],
        }

        try:
            movement_type = data["movement_type"]
            quantity = data["quantity"]

            if movement_type == MaterialMovement.MovementType.ENTRY:
                MaterialService.add_material(
                    material, quantity,
                    unit_cost=data["unit_cost"], **kwargs,
                )

            elif movement_type == MaterialMovement.MovementType.EXIT:
                MaterialService.remove_material(
                    material, quantity, **kwargs
                )

            elif movement_type == MaterialMovement.MovementType.LOSS:
                MaterialService.register_loss(
                    material, quantity, **kwargs
                )

            messages.success(request, "Movimentação registrada.")
            return redirect("production:material_detail", pk=pk)

        except (ProductionError, ValidationError) as exc:
            form.add_error(None, str(exc))

    return render_form(
        request, form, "Movimentar matéria-prima",
        "production:material_list", material=material,
    )

@role_required("owner","manager")
def bom_list(request):
    boms = BillOfMaterials.objects.select_related("product")
    search = request.GET.get("q","").strip()

    if search:
        boms = boms.filter(
            Q(name__icontains=search)
            | Q(product__name__icontains=search)
            | Q(product__sku__icontains=search)            
        )
    return render(
        request,
        "production/bom_list.html",
        production_context(
            "Fichas técnicas",
            page_obj=paginate(request,boms),
            search=search,
        ),
    )
@role_required("owner", "manager")
def bom_detail(request, pk):
    bom = get_object_or_404(
        BillOfMaterials.objects.select_related("product"),
        pk=pk,
    )

    capacity = None
    cost = None
    warning = None

    try:
        capacity = BillOfMaterialsService.calculate_capacity(bom)
        cost = BillOfMaterialsService.calculate_cost(bom, 1)

    except ProductionError as exc:
        warning = str(exc)

    return render(
        request,
        "production/bom_detail.html",
        production_context(
            bom.name,
            bom=bom,
            items=bom.items.select_related("material"),
            capacity=capacity,
            cost=cost,
            warning=warning,
        ),
    )

def handle_bom_form(request, bom=None):
    data = request.POST if request.method == "POST" else None
    form = BillOfMaterialsForm(data, instance=bom)

    formset = BillOfMaterialsItemFormSet(
        data,
        instance=form.instance,
        prefix="items",
    )

    if request.method == "POST":
        form_valid = form.is_valid()
        formset_valid = formset.is_valid()

        if form_valid and formset_valid:
            try:
                with transaction.atomic():
                    bom = form.save()
                    formset.instance = bom
                    formset.save()

                    if bom.is_active:
                        BillOfMaterialsService.validate_bom(bom)

                messages.success(request, "Ficha técnica salva.")
                return redirect(
                    "production:bom_detail",
                    pk=bom.pk,
                )

            except (ProductionError, ValidationError, IntegrityError) as exc:
                form.add_error(None, str(exc))

    return render(
        request,
        "production/bom_form.html",
        production_context(
            "Ficha técnica",
            form=form,
            formset=formset,
            bom=bom,
        ),
    )


@role_required("owner", "manager")
def bom_create(request):
    return handle_bom_form(request)


@role_required("owner", "manager")
def bom_update(request, pk):
    bom = get_object_or_404(BillOfMaterials, pk=pk)
    return handle_bom_form(request, bom)

@role_required("owner", "manager")
def order_list(request):
    orders = ProductionOrder.objects.select_related("product")
    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")

    if search:
        orders = orders.filter(
            Q(code__icontains=search)
            | Q(product__name__icontains=search)
        )

    if status in ProductionOrder.Status.values:
        orders = orders.filter(status=status)

    return render(
        request,
        "production/order_list.html",
        production_context(
            "Ordens de produção",
            page_obj=paginate(request, orders),
            search=search,
            selected_status=status,
            status_choices=ProductionOrder.Status.choices,
        ),
    )
@role_required("owner", "manager")
def order_detail(request, pk):
    order = get_object_or_404(
        ProductionOrder.objects.select_related(
            "product", "bill_of_materials",
            "created_by", "completed_by",
        ),
        pk=pk,
    )

    return render(
        request,
        "production/order_detail.html",
        production_context(
            order.code,
            order=order,
            consumptions=order.consumptions.select_related("material"),
        ),
    )
@role_required("owner", "manager")
def order_create(request):
    form = ProductionOrderForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data

        try:
            order = ProductionService.create_order(
                product=data["product"],
                quantity=data["quantity"],
                planned_date=data["planned_date"],
                notes=data["notes"],
                user=request.user,
            )

            messages.success(request, "Ordem de produção criada.")
            return redirect("production:order_detail", pk=order.pk)

        except (ProductionError, ValidationError) as exc:
            form.add_error(None, str(exc))
            
    return render_form(
        request, form, "Nova ordem de produção",
        "production:order_list",
    )
@role_required("owner", "manager")
@require_POST
def order_plan(request, pk):
    order = get_object_or_404(ProductionOrder, pk=pk)

    try:
        ProductionService.plan_order(order)
        messages.success(request, "Produção planejada.")

    except (ProductionError, ValidationError) as exc:
        messages.error(request, str(exc))

    return redirect("production:order_detail", pk=pk)


@role_required("owner", "manager")
@require_POST
def order_start(request, pk):
    order = get_object_or_404(ProductionOrder, pk=pk)

    try:
        ProductionService.start_order(order)
        messages.success(request, "Produção iniciada.")

    except (ProductionError, ValidationError) as exc:
        messages.error(request, str(exc))

    return redirect("production:order_detail", pk=pk)

@role_required("owner", "manager")
def order_complete(request, pk):
    order = get_object_or_404(ProductionOrder, pk=pk)

    if order.status != ProductionOrder.Status.IN_PROGRESS:
        messages.error(request, "A ordem não está em produção.")
        return redirect("production:order_detail", pk=pk)

    consumptions = list(
        order.consumptions.select_related("material")
        .order_by("material_id")
    )

    initial = [
        {
            "material_id": item.material_id,
            "consumed_quantity": item.planned_quantity,
            "waste_quantity": 0,
        }
        for item in consumptions
    ]

    data = request.POST if request.method == "POST" else None

    form = ProductionCompletionForm(data, order=order)

    formset = ProductionConsumptionFormSet(
        data,
        initial=initial,
        prefix="consumptions",
    )

    if request.method == "POST":
        form_valid = form.is_valid()
        formset_valid = formset.is_valid()

        if form_valid and formset_valid:
            try:
                actual_consumptions = {}

                for consumption_form in formset:
                    item = consumption_form.cleaned_data
                    material_id = item["material_id"]

                    if material_id in actual_consumptions:
                        raise ValidationError(
                            "Existem materiais duplicados."
                        )

                    actual_consumptions[material_id] = {
                        "consumed_quantity": item["consumed_quantity"],
                        "waste_quantity": item["waste_quantity"],
                    }

                expected_ids = {
                    item.material_id for item in consumptions
                }

                if set(actual_consumptions) != expected_ids:
                    raise ValidationError(
                        "Informe o consumo de todos os materiais da ordem."
                    )

                ProductionService.complete_order(
                    order=order,
                    produced_quantity=form.cleaned_data["produced_quantity"],
                    rejected_quantity=form.cleaned_data["rejected_quantity"],
                    actual_consumptions=actual_consumptions,
                    labor_cost=form.cleaned_data["labor_cost"],
                    overhead_cost=form.cleaned_data["overhead_cost"],
                    user=request.user,
                )

                messages.success(request, "Produção concluída com sucesso.")
                return redirect("production:order_detail", pk=pk)

            except (ProductionError, InventoryError, ValidationError) as exc:
                form.add_error(None, str(exc))

    consumption_rows = zip(consumptions, formset.forms)

    return render(
        request,
        "production/order_complete.html",
        production_context(
            "Concluir produção",
            order=order,
            form=form,
            formset=formset,
            consumption_rows=consumption_rows,
        ),
    )
@role_required("owner", "manager")
def order_cancel(request, pk):
    order = get_object_or_404(ProductionOrder, pk=pk)

    form = ProductionCancellationForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():
        try:
            ProductionService.cancel_order(
                order,
                reason=form.cleaned_data["reason"],
            )

            messages.success(request, "Ordem cancelada.")
            return redirect("production:order_detail", pk=pk)

        except (ProductionError, ValidationError) as exc:
            form.add_error(None, str(exc))

    return render_form(
        request, form, "Cancelar produção",
        "production:order_list", order=order,
    )