from django.contrib import messages
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.urls import reverse
from django.views.decorators.http import require_POST
from .storage_errors import save_catalog_form
from .models import Idol
from .idol_forms import IdolForm


@login_required
@permission_required(
    "catalog.view_idol",
    raise_exception=True,
)
def idol_list(request):

    search = request.GET.get("search", "").strip()

    idols = Idol.objects.select_related(
        "group"
    ).annotate(
        total_products=Count("products")
    )

    if search:

        idols = idols.filter(
            Q(name__icontains=search)
            | Q(real_name__icontains=search)
            | Q(group__name__icontains=search)
        )

    context = {
        "idols": idols,
        "search": search,
        "total_idols": Idol.objects.count(),
        "active_idols": Idol.objects.filter(
            is_active=True
        ).count(),
    }

    return render(
        request,
        "catalog/idol_list.html",
        context,
    )

@login_required
@permission_required(
    "catalog.add_idol",
    raise_exception=True,
)
def idol_create(request):

    origin = request.POST.get(
        "origin",
        request.GET.get("origin", ""),
    )

    if origin == "product":
        return_url = reverse("catalog:product_create")
    else:
        return_url = reverse("idols:list")

    if request.method == "POST":

        form = IdolForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            idol = save_catalog_form(form)

            if idol is not None:

                messages.success(
                    request,
                    f"Idol '{idol.name}' cadastrado com sucesso!"
                )

                return redirect(return_url)

    else:

        form = IdolForm()

    return render(
        request,
        "catalog/idol_form.html",
        {
            "form": form,
            "title": "Novo idol",
            "origin": origin,
            "return_url": return_url,
        },
    )

@login_required
@permission_required(
    "catalog.change_idol",
    raise_exception=True,
)
def idol_update(request, pk):

    idol = get_object_or_404(
        Idol,
        pk=pk,
    )

    if request.method == "POST":

        form = IdolForm(
            request.POST,
            request.FILES,
            instance=idol,
        )

        if form.is_valid():

            updated_idol = save_catalog_form(form)

            if updated_idol is not None:

                messages.success(
                    request,
                    "Idol atualizado com sucesso!"
                )

                return redirect("idols:list")

    else:

        form = IdolForm(instance=idol)

    return render(
        request,
        "catalog/idol_form.html",
        {
            "form": form,
            "idol": idol,
            "title": "Editar idol",
            "return_url": reverse("idols:list"),
        },
    )

@login_required
@permission_required(
    "catalog.change_idol",
    raise_exception=True,
)
@require_POST
def idol_toggle(request, pk):

    idol = get_object_or_404(
        Idol,
        pk=pk,
    )

    idol.is_active = not idol.is_active

    idol.save(
        update_fields=["is_active"]
    )

    messages.success(
        request,
        "Status do idol atualizado!",
    )

    return redirect("idols:list")


@login_required
@permission_required(
    "catalog.delete_idol",
    raise_exception=True,
)
@require_POST
def idol_delete(request, pk):

    idol = get_object_or_404(
        Idol,
        pk=pk,
    )

    try:

        idol.delete()

        messages.success(
            request,
            "Idol excluído com sucesso!",
        )

    except ProtectedError:

        messages.error(
            request,
            "Este idol possui produtos associados "
            "e não pode ser excluído.",
        )

    return redirect("idols:list")