from uuid import uuid4

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.views.decorators.http import require_POST

from accounts.decorators import role_required

from inventory.exceptions import InventoryError
from production.exceptions import ProductionError

from .models import Sale, Order

from .forms import (
    SaleForm,
    CartItemForm,
    PrepareSaleForm,
    PaymentForm,
    OrderForm,
    CancellationForm,
    RefundForm,
)

from .selectors import (
    get_sales,
    get_orders,
    get_commercial_stats,
)

from .services import (
    CartService,
    PaymentService,
    SaleService,
    OrderService,
    RefundService,
)

from .pdf import PDFService


commercial_access = role_required(
    "owner",
    "manager",
)


def commerce_context(title, **kwargs):

    return {
        "page_title": title,
        "active_page": "commerce",
        **kwargs,
    }


@commercial_access
def sale_list(request):

    search = request.GET.get("q", "")

    status = request.GET.get("status", "")

    sales = get_sales(
        search,
        status,
    )

    page = Paginator(
        sales,
        20,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "commerce/sale_list.html",
        commerce_context(
            "Gestão comercial",
            sales=page,
            search=search,
            selected_status=status,
            statuses=Sale.Status.choices,
            stats=get_commercial_stats(),
        ),
    )


@commercial_access
def sale_create(request):

    form = SaleForm(
        request.POST if request.method == "POST" else None
    )

    if form.is_valid():

        try:

            sale = CartService.create_sale(
                user=request.user,
                **form.cleaned_data,
            )

            return redirect(
                "commerce:sale_detail",
                pk=sale.pk,
            )

        except ValidationError as exc:

            form.add_error(
                None,
                " ".join(exc.messages),
            )

    return render(
        request,
        "commerce/form.html",
        commerce_context(
            "Nova venda",
            form=form,
        ),
    )


@commercial_access
def sale_detail(request, pk):

    sale = get_object_or_404(
        Sale.objects.prefetch_related(
            "items",
            "payments",
            "refunds",
        ),
        pk=pk,
    )

    order = Order.objects.filter(
        sale=sale
    ).first()

    remaining = (
        PaymentService.get_remaining_amount(
            sale
        )
    )

    return render(
        request,
        "commerce/sale_detail.html",
        commerce_context(
            sale.code,
            sale=sale,
            order=order,
            remaining=remaining,
            paid=PaymentService.get_paid_amount(sale),
            cart_form=CartItemForm(),
            prepare_form=PrepareSaleForm(
                prefix="prepare"
            ),
            payment_form=PaymentForm(
                initial={
                    "amount": remaining,
                }
            ),
            cancel_form=CancellationForm(
                prefix="cancel"
            ),
            refund_key=uuid4(),
        ),
    )


@commercial_access
@require_POST
def sale_action(request, pk):

    sale = get_object_or_404(
        Sale,
        pk=pk,
    )

    action = request.POST.get("action")

    try:

        if action == "add":

            form = CartItemForm(request.POST)

            if not form.is_valid():
                raise ValidationError(
                    "Confira o produto, quantidade e desconto."
                )

            CartService.add_item(
                sale=sale,
                **form.cleaned_data,
            )

        elif action == "remove":

            item_id = request.POST.get(
                "item_id", ""
            )

            if not item_id.isdigit():
                raise ValidationError(
                    "Item inválido."
                )

            CartService.remove_item(
                sale,
                int(item_id),
            )

        elif action == "prepare":

            form = PrepareSaleForm(
                request.POST,
                prefix="prepare",
            )

            if not form.is_valid():
                raise ValidationError(
                    "Desconto inválido."
                )

            SaleService.prepare_sale(
                sale=sale,
                user=request.user,
                **form.cleaned_data,
            )

        elif action == "payment":

            form = PaymentForm(request.POST)

            if not form.is_valid():
                raise ValidationError(
                    "Confira os dados do pagamento."
                )

            PaymentService.register_payment(
                sale=sale,
                user=request.user,
                **form.cleaned_data,
            )

        elif action == "complete":

            SaleService.complete_sale(
                sale,
                request.user,
            )

        elif action == "cancel":

            form = CancellationForm(
                request.POST,
                prefix="cancel",
            )

            if not form.is_valid():
                raise ValidationError(
                    "Informe o motivo do cancelamento."
                )

            SaleService.cancel_sale(
                sale=sale,
                user=request.user,
                **form.cleaned_data,
            )

        elif action == "refund":

            form = RefundForm(request.POST)

            if not form.is_valid():
                raise ValidationError(
                    "Confira os dados da devolução."
                )

            RefundService.return_item(
                sale=sale,
                user=request.user,
                **form.cleaned_data,
            )

        elif action in [
            "production",
            "ready",
        ]:

            order = get_object_or_404(
                Order,
                sale=sale,
            )

            if action == "production":

                OrderService.start_production(
                    order,
                    request.user,
                )

            else:

                OrderService.mark_ready(
                    order,
                    request.user,
                )

        else:

            raise ValidationError(
                "Operação desconhecida."
            )

        messages.success(
            request,
            "Operação realizada com sucesso."
        )

    except (
        ValidationError,
        InventoryError,
        ProductionError,
    ) as exc:

        error = (
            " ".join(exc.messages)
            if isinstance(exc, ValidationError)
            else str(exc)
        )

        messages.error(
            request,
            error,
        )

    return redirect(
        "commerce:sale_detail",
        pk=sale.pk,
    )


@commercial_access
def order_list(request):

    search = request.GET.get("q", "")

    orders = get_orders(search)

    page = Paginator(
        orders,
        20,
    ).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "commerce/order_list.html",
        commerce_context(
            "Encomendas",
            orders=page,
            search=search,
        ),
    )


@commercial_access
def order_create(request):

    form = OrderForm(
        request.POST if request.method == "POST" else None
    )

    if form.is_valid():

        try:

            order = OrderService.create_order(
                user=request.user,
                **form.cleaned_data,
            )

            return redirect(
                "commerce:sale_detail",
                pk=order.sale_id,
            )

        except ValidationError as exc:

            form.add_error(
                None,
                " ".join(exc.messages),
            )

    return render(
        request,
        "commerce/form.html",
        commerce_context(
            "Nova encomenda",
            form=form,
        ),
    )


@commercial_access
def sale_pdf(request, pk):

    sale = get_object_or_404(
        Sale,
        pk=pk,
    )

    return PDFService.sale_receipt(
        sale
    )