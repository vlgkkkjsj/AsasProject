from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path


urlpatterns = [

    path("admin/", admin.site.urls),

    path(
        "accounts/",
        include("accounts.urls"),
    ),

    path(
        "catalogo/",
        include("catalog.urls"),
    ),

    path(
        "",
        include("core.urls"),
    ),
    path("estoque/", include("inventory.urls")),
    
    path("producao/", include("production.urls")),
    
    path(
    "comercial/",
    include("commerce.urls"),
    ),

    path(
        "financeiro/",
        include("finance.urls"),
    ),
    path(
        "ia/",
        include("intelligence.urls")
    ),
    path(
        "catalog/categories/",
        include("catalog.category_urls"),
    ),
    path(
    "catalog/idols/",
    include("catalog.idol_urls"),
    ),
    path(
    "catalog/groups/",
    include("catalog.group_urls"),
    ),
    path(
        "catalog/collections/",
        include("catalog.collection_urls"),
    ),

    ]


if settings.DEBUG:

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )


admin.site.site_header = "AsasProject"

admin.site.site_title = "AsasProject"

admin.site.index_title = "Administração"