from io import BytesIO
from xml.sax.saxutils import escape

from django.http import FileResponse
from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A5
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from .services.payments import paid


class PDFService:

    @staticmethod
    def currency(value):

        formatted = f"{value:,.2f}"

        formatted = (
            formatted
            .replace(",", "_")
            .replace(".", ",")
            .replace("_", ".")
        )

        return f"R$ {formatted}"

    @classmethod
    def sale_receipt(cls, sale):

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A5,
            rightMargin=12 * mm,
            leftMargin=12 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
            title=f"Asas de Papel - {sale.code}",
        )

        styles = getSampleStyleSheet()

        styles["Title"].textColor = (
            colors.HexColor("#67258B")
        )

        elements = []

        elements.append(
            Paragraph(
                "Asas de Papel",
                styles["Title"],
            )
        )

        elements.append(
            Paragraph(
                "Comprovante comercial",
                styles["Heading2"],
            )
        )

        elements.append(
            Spacer(1, 8)
        )

        elements.append(
            Paragraph(
                escape(sale.code),
                styles["Normal"],
            )
        )

        date = sale.created_at

        if timezone.is_aware(date):

            date = timezone.localtime(date)

        elements.append(
            Paragraph(
                date.strftime("%d/%m/%Y às %H:%M"),
                styles["Normal"],
            )
        )

        elements.append(
            Paragraph(
                escape(sale.get_status_display()),
                styles["Normal"],
            )
        )

        elements.append(
            Spacer(1, 16)
        )

        data = [
            [
                "Produto",
                "Qtd.",
                "Total",
            ]
        ]

        for item in sale.items.all():

            data.append(
                [
                    Paragraph(
                        escape(item.product_name),
                        styles["Normal"],
                    ),
                    str(item.quantity),
                    cls.currency(item.total_amount),
                ]
            )

        table = Table(
            data,
            colWidths=[
                65 * mm,
                15 * mm,
                36 * mm,
            ],
            repeatRows=1,
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#67258B"),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [
                            colors.white,
                            colors.HexColor("#F7EDFC"),
                        ],
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        9,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                ]
            )
        )

        elements.append(table)

        elements.append(
            Spacer(1, 15)
        )

        values = [
            ("Subtotal", sale.subtotal),
            ("Descontos", sale.discount_amount),
            ("Total original", sale.total_amount),
            ("Recebido após estornos", paid(sale)),
        ]

        for label, value in values:

            elements.append(
                Paragraph(
                    f"{label}: {cls.currency(value)}",
                    styles["Normal"],
                )
            )

        elements.append(
            Spacer(1, 14)
        )

        elements.append(
            Paragraph(
                "Pagamentos",
                styles["Heading3"],
            )
        )

        for payment in sale.payments.all():

            elements.append(
                Paragraph(
                    f"{escape(payment.get_method_display())} "
                    f"— {cls.currency(payment.amount)} "
                    f"({escape(payment.get_status_display())})",
                    styles["Normal"],
                )
            )

            if payment.change_amount:

                elements.append(
                    Paragraph(
                        f"Troco: {cls.currency(payment.change_amount)}",
                        styles["Normal"],
                    )
                )

        for refund in sale.refunds.all():

            elements.append(
                Paragraph(
                    f"Estorno registrado: "
                    f"{cls.currency(refund.total_amount)}",
                    styles["Normal"],
                )
            )

        elements.append(
            Spacer(1, 20)
        )

        elements.append(
            Paragraph(
                "Obrigada por apoiar nosso trabalho!",
                styles["Normal"],
            )
        )

        elements.append(
            Spacer(1, 8)
        )

        elements.append(
            Paragraph(
                "Documento sem valor fiscal.",
                styles["Normal"],
            )
        )

        document.build(elements)

        buffer.seek(0)

        return FileResponse(
            buffer,
            as_attachment=True,
            filename=f"{sale.code}.pdf",
            content_type="application/pdf",
        )