from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.views.decorators.http import require_POST

from accounts.decorators import role_required

from .forms import ProductForm
from .models import Category, Product
from .services import (
    deactivate_product,
    save_product,
)


@role_required("owner", "manager")
def product_list(request):

    products = Product.objects.select_related(
        "category",
        "group",
        "idol",
        "collection",
    )

    stats = products.aggregate(
        total=Count("id"),

        active=Count(
            "id",
            filter=Q(status=Product.Status.ACTIVE),
        ),

        made_to_order=Count(
            "id",
            filter=Q(made_to_order=True),
        ),
    )

    search = request.GET.get("q", "").strip()

    category = request.GET.get("category", "")

    status = request.GET.get("status", "")

    if search:

        products = products.filter(
            Q(name__icontains=search)
            | Q(sku__icontains=search)
            | Q(group__name__icontains=search)
            | Q(idol__name__icontains=search)
        )

    if category.isdigit():

        products = products.filter(
            category_id=category,
        )

    if status in Product.Status.values:

        products = products.filter(
            status=status,
        )

    products = products.order_by("name", "pk")

    paginator = Paginator(products, 12)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    query_params = request.GET.copy()

    query_params.pop("page", None)

    context = {
        "page_title": "Catálogo",
        "active_page": "catalog",

        "products": page_obj,
        "page_obj": page_obj,
        "stats": stats,

        "categories": Category.objects.all(),
        "status_choices": Product.Status.choices,

        "search": search,
        "selected_category": category,
        "selected_status": status,

        "query_string": query_params.urlencode(),
    }

    return render(
        request,
        "catalog/product_list.html",
        context,
    )


@role_required("owner", "manager")
def product_detail(request, pk):

    product = get_object_or_404(
        Product.objects.select_related(
            "category",
            "group",
            "idol",
            "collection",
        ),
        pk=pk,
    )

    return render(
        request,
        "catalog/product_detail.html",
        {
            "page_title": product.name,
            "active_page": "catalog",
            "product": product,
        },
    )


def handle_product_form(request, product=None):

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product,
        )

        if form.is_valid():

            try:

                saved_product = save_product(form)

            except ValidationError as exc:

                form.add_error(None, exc)

            except IntegrityError:

                form.add_error(
                    None,
                    "Não foi possível salvar. "
                    "Verifique se o SKU já existe.",
                )

            else:

                messages.success(
                    request,
                    "Produto salvo com sucesso!",
                )

                return redirect(
                    "catalog:product_detail",
                    pk=saved_product.pk,
                )

    else:

        form = ProductForm(instance=product)

    title = (
        "Editar produto"
        if product
        else "Novo produto"
    )

    return render(
        request,
        "catalog/product_form.html",
        {
            "page_title": title,
            "active_page": "catalog",
            "form": form,
            "product": product,
        },
    )


@role_required("owner", "manager")
def product_create(request):

    return handle_product_form(request)


@role_required("owner", "manager")
def product_update(request, pk):

    product = get_object_or_404(
        Product,
        pk=pk,
    )

    return handle_product_form(
        request,
        product=product,
    )


@role_required("owner", "manager")
@require_POST
def product_deactivate(request, pk):

    product = get_object_or_404(
        Product,
        pk=pk,
    )

    deactivate_product(product)

    messages.success(
        request,
        "Produto desativado com sucesso.",
    )

    return redirect(
        "catalog:product_detail",
        pk=product.pk,
    )