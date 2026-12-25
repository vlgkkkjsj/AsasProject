from django.contrib import messages
from django.db.models import Count, Q

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.decorators import role_required

from .models import ArtistGroup
from .group_forms import ArtistGroupForm
from .storage_errors import save_catalog_form


@role_required("owner", "manager")
def group_list(request):

    search = request.GET.get(
        "search",
        ""
    ).strip()

    groups = ArtistGroup.objects.annotate(
        total_idols=Count(
            "idols",
            distinct=True
        ),
        total_products=Count(
            "products",
            distinct=True
        ),
    ).order_by("name")

    if search:

        groups = groups.filter(
            Q(name__icontains=search)
            | Q(fandom__icontains=search)
            | Q(agency__icontains=search)
        )

    context = {

        "page_title": "Grupos musicais",

        "active_page": "artist_groups",

        "groups": groups,

        "search": search,

        "total_groups": ArtistGroup.objects.count(),

        "active_groups": ArtistGroup.objects.filter(
            is_active=True
        ).count(),
    }

    return render(
        request,
        "catalog/group_list.html",
        context
    )


@role_required("owner", "manager")
def group_form(request, pk=None):

    group = None

    if pk is not None:

        group = get_object_or_404(
            ArtistGroup,
            pk=pk
        )

    origin = request.POST.get(
        "origin",
        request.GET.get("origin", "")
    )

    destinations = {
        "product": "catalog:product_create",
        "idol": "idols:create",
    }

    return_url = reverse(
        destinations.get(
            origin,
            "artist_groups:list"
        )
    )

    if request.method == "POST":

        form = ArtistGroupForm(
            request.POST,
            request.FILES,
            instance=group
        )

        if form.is_valid():

            artist_group = save_catalog_form(form)

            if artist_group is not None:

                messages.success(
                    request,
                    f"Grupo '{artist_group.name}' salvo com sucesso!"
                )

                return redirect(return_url)

    else:

        form = ArtistGroupForm(
            instance=group
        )

    title = (
        "Editar grupo musical"
        if group
        else "Novo grupo musical"
    )

    context = {

        "form": form,

        "group": group,

        "origin": origin,

        "return_url": return_url,

        "title": title,

        "page_title": title,

        "active_page": "artist_groups",
    }

    return render(
        request,
        "catalog/group_form.html",
        context
    )


@role_required("owner", "manager")
@require_POST
def group_toggle(request, pk):

    group = get_object_or_404(
        ArtistGroup,
        pk=pk
    )

    group.is_active = not group.is_active

    group.save(
        update_fields=["is_active"]
    )

    messages.success(
        request,
        "Situação do grupo atualizada!"
    )

    return redirect(
        "artist_groups:list"
    )