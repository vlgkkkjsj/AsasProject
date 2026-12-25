import os

from django.shortcuts import render, redirect

from django.views.decorators.cache import (
    never_cache
)

from django.views.decorators.http import (
    require_http_methods
)

from accounts.decorators import role_required

from core.services import DashboardService

from .services import (
    TASKS,
    generate,
    indicators
)


@never_cache
@role_required("owner", "manager")
@require_http_methods(["GET", "POST"])
def assistant(request):

    slot = f"asas_last_{request.user.pk}"

    if (
        request.method == "POST"
        and "clear" in request.POST
    ):

        request.session.pop(
            slot,
            None
        )

        return redirect(
            "intelligence:assistant"
        )

    data = DashboardService.get_dashboard_data(
        include_finance=True
    )

    if request.method == "POST":

        question = (
            TASKS.get(request.POST.get("task"))
            or request.POST.get(
                "question", ""
            ).strip()
        )

        share = (
            os.getenv("ASAS_SHARE_COUNTS") == "1"
            and request.POST.get("share") == "on"
        )

        if not 1 <= len(question) <= 500:

            result = {
                "error": (
                    "Escreva uma pergunta "
                    "de até 500 caracteres."
                )
            }

        else:

            answer, error = generate(
                request.user.pk,
                question,
                indicators(data) if share else {}
            )

            result = {
                "question": question,
                "answer": answer,
                "error": error,
                "shared": share,
            }

        request.session[slot] = result

        return redirect(
            "intelligence:assistant"
        )

    context = {
        "page_title": "Asas AI Manager",
        "active_page": "intelligence",

        "tasks": TASKS,

        "allow_counts": (
            os.getenv("ASAS_SHARE_COUNTS") == "1"
        ),

        "d": data,

        "stats": indicators(data),

        "ready": bool(
            os.getenv(
                "GEMINI_API_KEY",
                ""
            ).strip()
        ),

        "last": request.session.get(slot),
    }

    return render(
        request,
        "intelligence/assistant.html",
        context
    )