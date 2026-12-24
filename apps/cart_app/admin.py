from .models import OrderModel, OrderItemModel
import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from jalali_date import datetime2jalali
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display


class OrderItemInline(TabularInline):
    model = OrderItemModel
    extra = 0
    can_delete = False
    show_change_link = False
    fields = (
        "product_name",
        "product_id_snapshot",
        "quantity",
        "unit_price_toman",
        "line_total_toman",
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrderModel)
class OrderAdmin(ModelAdmin):
    inlines = [OrderItemInline]
    list_display = (
        "order_heading",
        "phone",
        "total_amount_display",
        "payment_status_display",
        "created_at_display",
    )

    list_filter = (
        "payment_status",
        "is_sms_sent",
        "created_at",
    )

    search_fields = (
        "order_uuid",
        "first_name",
        "last_name",
        "phone",
        "email",
    )

    readonly_fields = (
        "order_uuid",
        "total_amount_toman",
        "payment_status",
        "created_at",
    )

    date_hierarchy = "created_at"

    list_per_page = 50
    list_fullwidth = True
    list_filter_sheet = True
    warn_unsaved_form = True

    fieldsets = (
        (
            _("Order information"),
            {
                "classes": ["tab"],
                "fields": (
                    "order_uuid",
                    "user",
                    "first_name",
                    "last_name",
                    "phone",
                    "email",
                ),
            },
        ),
        (
            _("Shipping information"),
            {
                "classes": ["tab"],
                "fields": (
                    "state",
                    "postal_code",
                    "address",
                    "note",
                ),
            },
        ),
        (
            _("Payment information"),
            {
                "classes": ["tab"],
                "fields": (
                    "total_amount_toman",
                    "payment_status",
                    "is_sms_sent",
                ),
            },
        ),
        (
            _("Dates"),
            {
                "classes": ["tab"],
                "fields": (
                    "created_at",
                ),
            },
        ),
    )

    @display(header=True, description=_("Order"))
    def order_heading(self, obj):
        return [
            f"#{obj.pk}",
            f"{obj.first_name} {obj.last_name}",
            str(obj.order_uuid)[:8],
        ]

    @display(
        description=_("Total amount"),
        formatting="price",
        ordering="total_amount_toman",
    )
    def total_amount_display(self, obj):
        return obj.total_amount_toman

    @display(
        description=_("Payment status"),
        label={
            OrderModel.PaymentStatus.PENDING: "warning",
            OrderModel.PaymentStatus.PAID: "success",
            OrderModel.PaymentStatus.FAILED: "danger",
            OrderModel.PaymentStatus.CANCELLED: "danger",
            OrderModel.PaymentStatus.EXPIRED: "secondary",
        },
    )
    def payment_status_display(self, obj):
        return obj.get_payment_status_display()

    @display(
        description=_("Created at"),
        ordering="created_at",
    )
    def created_at_display(self, obj):
        value = timezone.localtime(obj.created_at)

        if timezone.get_current_timezone_name() and (
            __import__("django.utils.translation", fromlist=["get_language"])
            .get_language() == "fa"
        ):
            return datetime2jalali(value).strftime(
                "%Y/%m/%d - %H:%M"
            )

        return value.strftime("%Y-%m-%d %H:%M")

    actions = ["export_selected_csv"]

    @admin.action(description=_("Export selected orders as CSV"))
    def export_selected_csv(self, request, queryset):

        response = HttpResponse(
            content_type="text/csv; charset=utf-8",
        )

        response["Content-Disposition"] = (
            'attachment; filename="orders.csv"'
        )

        response.write("\ufeff")

        writer = csv.writer(response)

        writer.writerow(
            [
                "Order UUID",
                "Customer",
                "Phone",
                "Email",
                "Total (Toman)",
                "Payment status",
                "Created at",
            ]
        )

        for order in queryset.iterator():
            writer.writerow(
                [
                    order.order_uuid,
                    f"{order.first_name} {order.last_name}",
                    order.phone,
                    order.email or "",
                    order.total_amount_toman,
                    order.get_payment_status_display(),
                    order.created_at.isoformat(),
                ]
            )

        return response
