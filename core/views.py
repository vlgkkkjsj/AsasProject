from django.shortcuts import render

from accounts.decorators import role_required

from .services import DashboardService


@role_required("owner", "manager")
def dashboard(request):

    data = DashboardService.get_dashboard_data(
        include_finance=True
    )

    context = {
        "page_title": "Visão geral",
        "active_page": "dashboard",
        "d": data,
    }

    return render(
        request,
        "dashboard/index.html",
        context,
    )
@role_required("owner", "manager")
def guide(request):

    context = {
        "page_title": "Primeiros passos",
        "active_page": "guide",
    }

    return render(
        request,
        "dashboard/guide.html",
        context
    )