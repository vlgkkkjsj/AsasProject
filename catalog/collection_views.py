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

from .models import Collection
from .collection_forms import CollectionForm
from .storage_errors import save_catalog_form


@role_required("owner", "manager")
def collection_list(request):

    search = request.GET.get(
        "search",
        ""
    ).strip()

    collections = Collection.objects.select_related(
        "group"
    ).annotate(
        total_products=Count("products")
    ).order_by("name")

    if search:

        collections = collections.filter(
            Q(name__icontains=search)
            | Q(group__name__icontains=search)
            | Q(description__icontains=search)
        )

    context = {
        "page_title": "Coleções",
        "active_page": "collections",
        "collections": collections,
        "search": search,

        "total_collections": (
            Collection.objects.count()
        ),

        "active_collections": (
            Collection.objects.filter(
                is_active=True
            ).count()
        ),
    }

    return render(
        request,
        "catalog/collection_list.html",
        context,
    )


@role_required("owner", "manager")
def collection_form(request, pk=None):

    collection = None

    if pk is not None:

        collection = get_object_or_404(
            Collection,
            pk=pk,
        )

    origin = request.POST.get(
        "origin",
        request.GET.get("origin", "")
    )

    destinations = {
        "product": "catalog:product_create",
    }

    return_url = reverse(
        destinations.get(
            origin,
            "collections:list"
        )
    )

    if request.method == "POST":

        form = CollectionForm(
            request.POST,
            request.FILES,
            instance=collection,
        )

        if form.is_valid():

            saved_collection = save_catalog_form(
                form
            )

            if saved_collection is not None:

                messages.success(
                    request,
                    f"Coleção '{saved_collection.name}' salva com sucesso!"
                )

                return redirect(return_url)

    else:

        form = CollectionForm(
            instance=collection
        )

    context = {
        "form": form,
        "collection": collection,
        "origin": origin,
        "return_url": return_url,
        "active_page": "collections",

        "title": (
            "Editar coleção"
            if collection
            else "Nova coleção"
        ),
    }

    return render(
        request,
        "catalog/collection_form.html",
        context,
    )


@role_required("owner", "manager")
@require_POST
def collection_toggle(request, pk):

    collection = get_object_or_404(
        Collection,
        pk=pk,
    )

    collection.is_active = (
        not collection.is_active
    )

    collection.save(
        update_fields=["is_active"]
    )

    messages.success(
        request,
        "Situação da coleção atualizada!"
    )

    return redirect("collections:list")