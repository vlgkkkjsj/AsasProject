
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from catalog.models import Product

from .exceptions import InventoryError
from .forms import (
    StockMovementForm,
    StockAdjustmentForm,
    StockConfigurationForm,
)
from .models import Stock, StockMovement
from .services import InventoryService


@role_required("owner", "manager")
def stock_list(request):

    stocks = Stock.objects.select_related(
        "product",
        "product__category",
        "product__group",
    ).annotate(
        available=F("quantity") - F("reserved_quantity"),
    )

    stats = stocks.aggregate(
        total_products=Count("pk"),

        total_quantity=Sum(
            "quantity",
            default=0,
        ),

        total_reserved=Sum(
            "reserved_quantity",
            default=0,
        ),

        total_available=Sum(
            "available",
            default=0,
        ),

        low_stock=Count(
            "pk",
            filter=Q(
                available__gt=0,
                available__lte=F("minimum_quantity"),
                product__status=Product.Status.ACTIVE,
            ),
        ),

        out_of_stock=Count(
            "pk",
            filter=Q(
                available=0,
                product__status=Product.Status.ACTIVE,
            ),
        ),
    )

    search = request.GET.get("q", "").strip()
    selected_status = request.GET.get("status", "")

    if search:

        stocks = stocks.filter(
            Q(product__name__icontains=search)
            | Q(product__sku__icontains=search)
            | Q(location__icontains=search)
        )

    if selected_status == "available":

        stocks = stocks.filter(
            available__gt=F("minimum_quantity"),
        )

    elif selected_status == "low_stock":

        stocks = stocks.filter(
            available__gt=0,
            available__lte=F("minimum_quantity"),
        )

    elif selected_status == "out_of_stock":

        stocks = stocks.filter(
            available=0,
        )

    stocks = stocks.order_by(
        "product__name",
        "pk",
    )

    paginator = Paginator(stocks, 15)

    page_obj = paginator.get_page(
        request.GET.get("page"),
    )

    query_params = request.GET.copy()
    query_params.pop("page", None)

    context = {
        "page_title": "Estoque",
        "active_page": "inventory",
        "stocks": page_obj.object_list,
        "page_obj": page_obj,
        "stats": stats,
        "search": search,
        "selected_status": selected_status,
        "query_string": query_params.urlencode(),
    }

    return render(
        request,
        "inventory/stock_list.html",
        context,
    )


@role_required("owner", "manager")
def stock_detail(request, pk):

    stock = get_object_or_404(
        Stock.objects.select_related(
            "product",
            "product__category",
        ),
        pk=pk,
    )

    movements = stock.movements.select_related(
        "performed_by",
    ).order_by(
        "-created_at",
        "-pk",
    )

    paginator = Paginator(movements, 20)

    page_obj = paginator.get_page(
        request.GET.get("page"),
    )

    context = {
        "page_title": stock.product.name,
        "active_page": "inventory",
        "stock": stock,
        "movements": page_obj.object_list,
        "page_obj": page_obj,
    }

    return render(
        request,
        "inventory/stock_detail.html",
        context,
    )


@role_required("owner", "manager")
def stock_movement(request, pk):

    stock = get_object_or_404(
        Stock.objects.select_related("product"),
        pk=pk,
    )

    if request.method == "POST":

        form = StockMovementForm(request.POST)

        if form.is_valid():

            movement_type = form.cleaned_data[
                "movement_type"
            ]

            quantity = form.cleaned_data[
                "quantity"
            ]

            kwargs = {
                "user": request.user,
                "reason": form.cleaned_data["reason"],
                "reference": form.cleaned_data["reference"],
                "source": StockMovement.Source.MANUAL,
            }

            try:

                if movement_type == StockMovement.MovementType.ENTRY:

                    InventoryService.add_stock(
                        product=stock.product,
                        quantity=quantity,
                        **kwargs,
                    )

                elif movement_type == StockMovement.MovementType.EXIT:

                    InventoryService.remove_stock(
                        product=stock.product,
                        quantity=quantity,
                        **kwargs,
                    )

                else:

                    raise ValidationError(
                        "Tipo de movimentação inválido."
                    )

            except (InventoryError, ValidationError) as exc:

                form.add_error(None, exc if isinstance(
                    exc, ValidationError
                ) else str(exc))

            else:

                messages.success(
                    request,
                    "Movimentação registrada com sucesso.",
                )

                return redirect(
                    "inventory:stock_detail",
                    pk=stock.pk,
                )

    else:

        form = StockMovementForm()

    context = {
        "page_title": "Nova movimentação",
        "active_page": "inventory",
        "stock": stock,
        "form": form,
        "form_title": "Movimentação de estoque",
        "submit_label": "Registrar movimentação",
    }

    return render(
        request,
        "inventory/stock_form.html",
        context,
    )


@role_required("owner", "manager")
def stock_adjustment(request, pk):

    stock = get_object_or_404(
        Stock.objects.select_related("product"),
        pk=pk,
    )

    if request.method == "POST":

        form = StockAdjustmentForm(request.POST)

        if form.is_valid():

            try:

                movement = InventoryService.adjust_stock(
                    product=stock.product,
                    new_quantity=form.cleaned_data[
                        "new_quantity"
                    ],
                    user=request.user,
                    reason=form.cleaned_data["reason"],
                )

            except (InventoryError, ValidationError) as exc:

                form.add_error(None, str(exc))

            else:

                if movement is None:

                    messages.info(
                        request,
                        "O estoque já possui essa quantidade.",
                    )

                else:

                    messages.success(
                        request,
                        "Estoque ajustado com sucesso.",
                    )

                return redirect(
                    "inventory:stock_detail",
                    pk=stock.pk,
                )

    else:

        form = StockAdjustmentForm(
            initial={
                "new_quantity": stock.quantity,
            },
        )

    context = {
        "page_title": "Ajustar estoque",
        "active_page": "inventory",
        "stock": stock,
        "form": form,
        "form_title": "Ajuste de estoque físico",
        "submit_label": "Confirmar ajuste",
    }

    return render(
        request,
        "inventory/stock_form.html",
        context,
    )


@role_required("owner", "manager")
def stock_configuration(request, pk):

    stock = get_object_or_404(
        Stock.objects.select_related("product"),
        pk=pk,
    )

    if request.method == "POST":

        form = StockConfigurationForm(request.POST)

        if form.is_valid():

            try:

                InventoryService.configure_stock(
                    product=stock.product,
                    minimum_quantity=form.cleaned_data[
                        "minimum_quantity"
                    ],
                    location=form.cleaned_data["location"],
                )

            except (InventoryError, ValidationError) as exc:

                form.add_error(None, str(exc))

            else:

                messages.success(
                    request,
                    "Configurações salvas com sucesso.",
                )

                return redirect(
                    "inventory:stock_detail",
                    pk=stock.pk,
                )

    else:

        form = StockConfigurationForm(
            initial={
                "minimum_quantity": stock.minimum_quantity,
                "location": stock.location,
            },
        )

    context = {
        "page_title": "Configurar estoque",
        "active_page": "inventory",
        "stock": stock,
        "form": form,
        "form_title": "Configurações de estoque",
        "submit_label": "Salvar configurações",
    }

    return render(
        request,
        "inventory/stock_form.html",
        context,
    )
