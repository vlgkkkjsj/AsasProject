from django.contrib import messages

from django.core.exceptions import ValidationError

from django.core.paginator import Paginator

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.utils import timezone

from django.views.decorators.http import require_POST

from accounts.decorators import role_required

from .models import Expense

from .services import (
    ExpenseService,
    FinanceService,
)

from .forms import (
    ExpenseForm,
    ExpenseCancellationForm,
    FinanceFilterForm,
)


finance_access = role_required(
    "owner",
    "manager",
)


@finance_access
def dashboard(request):

    today = timezone.localdate()

    start = today.replace(day=1)

    end = today

    if "start" in request.GET or "end" in request.GET:

        form = FinanceFilterForm(
            request.GET
        )

        if form.is_valid():

            start = form.cleaned_data["start"]

            end = form.cleaned_data["end"]

    else:

        form = FinanceFilterForm(
            initial={
                "start": start,
                "end": end,
            }
        )

    summary = FinanceService.get_summary(
        start,
        end,
    )

    categories = (
        FinanceService.expenses_by_category(
            start,
            end,
        )
    )

    expenses = (
        Expense.objects
        .select_related("created_by")
        .order_by("-created_at")
    )

    page = Paginator(
        expenses,
        20,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "finance/dashboard.html",
        {
            "page_title": "Financeiro",
            "active_page": "finance",
            "summary": summary,
            "categories": categories,
            "expenses": page,
            "filter_form": form,
            "start": start,
            "end": end,
        },
    )


@finance_access
def expense_create(request):

    form = ExpenseForm(
        request.POST if request.method == "POST" else None
    )

    if form.is_valid():

        try:

            ExpenseService.create_expense(
                user=request.user,
                **form.cleaned_data,
            )

            messages.success(
                request,
                "Despesa cadastrada."
            )

            return redirect(
                "finance:dashboard"
            )

        except ValidationError as exc:

            form.add_error(
                None,
                " ".join(exc.messages),
            )

    return render(
        request,
        "commerce/form.html",
        {
            "page_title": "Nova despesa",
            "active_page": "finance",
            "form": form,
        },
    )


@finance_access
@require_POST
def expense_pay(request, pk):

    expense = get_object_or_404(
        Expense,
        pk=pk,
    )

    try:

        ExpenseService.pay_expense(
            expense,
            request.user,
        )

        messages.success(
            request,
            "Pagamento registrado."
        )

    except ValidationError as exc:

        messages.error(
            request,
            " ".join(exc.messages),
        )

    return redirect(
        "finance:dashboard"
    )


@finance_access
@require_POST
def expense_cancel(request, pk):

    expense = get_object_or_404(
        Expense,
        pk=pk,
    )

    form = ExpenseCancellationForm(
        request.POST
    )

    if form.is_valid():

        try:

            ExpenseService.cancel_expense(
                expense=expense,
                user=request.user,
                **form.cleaned_data,
            )

            messages.success(
                request,
                "Despesa cancelada."
            )

        except ValidationError as exc:

            messages.error(
                request,
                " ".join(exc.messages),
            )

    else:

        messages.error(
            request,
            "Informe o motivo do cancelamento."
        )

    return redirect(
        "finance:dashboard"
    )