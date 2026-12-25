
from django.contrib import messages
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
from django.db.models import Count
from django.db.models.deletion import ProtectedError
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Category
from .category_forms import CategoryForm


# ==========================================
# LISTAGEM DE CATEGORIAS
# ==========================================

@login_required
@permission_required(
    "catalog.view_category",
    raise_exception=True,
)
def category_list(request):

    search = request.GET.get("search", "").strip()

    categories = Category.objects.annotate(
        total_products=Count("products")
    ).order_by("name")

    if search:

        categories = categories.filter(
            name__icontains=search
        )

    context = {
        "categories": categories,
        "search": search,
        "total_categories": Category.objects.count(),
        "active_categories": Category.objects.filter(
            is_active=True
        ).count(),
    }

    return render(
        request,
        "catalog/category_list.html",
        context,
    )


# ==========================================
# CRIACAO DE CATEGORIA
# ==========================================

@login_required
@permission_required(
    "catalog.add_category",
    raise_exception=True,
)
def category_create(request):

    origin = request.POST.get(
        "origin",
        request.GET.get("origin", ""),
    )

    # Identifica a origem da navegacao

    if origin == "product":

        return_url = reverse(
            "catalog:product_create"
        )

    else:

        return_url = reverse(
            "categories:list"
        )

    # Processamento do formulario

    if request.method == "POST":

        form = CategoryForm(request.POST)

        if form.is_valid():

            category = form.save()

            messages.success(
                request,
                f"Categoria '{category.name}' criada com sucesso!",
            )

            return redirect(return_url)

    else:

        form = CategoryForm()

    context = {
        "form": form,
        "title": "Nova categoria",
        "origin": origin,
        "return_url": return_url,
    }

    return render(
        request,
        "catalog/category_form.html",
        context,
    )


# ==========================================
# EDICAO DE CATEGORIA
# ==========================================

@login_required
@permission_required(
    "catalog.change_category",
    raise_exception=True,
)
def category_update(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk,
    )

    return_url = reverse(
        "categories:list"
    )

    if request.method == "POST":

        form = CategoryForm(
            request.POST,
            instance=category,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Categoria atualizada com sucesso!",
            )

            return redirect(return_url)

    else:

        form = CategoryForm(
            instance=category
        )

    context = {
        "form": form,
        "category": category,
        "title": "Editar categoria",
        "origin": "",
        "return_url": return_url,
    }

    return render(
        request,
        "catalog/category_form.html",
        context,
    )


# ==========================================
# ALTERACAO DE STATUS
# ==========================================

@login_required
@permission_required(
    "catalog.change_category",
    raise_exception=True,
)
@require_POST
def category_toggle(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk,
    )

    category.is_active = not category.is_active

    category.save(
        update_fields=["is_active"]
    )

    if category.is_active:

        messages.success(
            request,
            f"Categoria '{category.name}' ativada com sucesso!",
        )

    else:

        messages.success(
            request,
            f"Categoria '{category.name}' desativada com sucesso!",
        )

    return redirect("categories:list")


# ==========================================
# EXCLUSAO DE CATEGORIA
# ==========================================

@login_required
@permission_required(
    "catalog.delete_category",
    raise_exception=True,
)
@require_POST
def category_delete(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk,
    )

    category_name = category.name

    try:

        category.delete()

        messages.success(
            request,
            f"Categoria '{category_name}' excluída com sucesso!",
        )

    except ProtectedError:

        messages.error(
            request,
            "Esta categoria possui produtos associados "
            "e não pode ser excluída. "
            "Você pode desativá-la.",
        )

    return redirect("categories:list")
