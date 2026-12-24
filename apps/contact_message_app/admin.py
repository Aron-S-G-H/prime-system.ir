from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils import timezone
from django.utils.text import Truncator
from django.utils.translation import gettext_lazy as _
from jalali_date import datetime2jalali
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import ContactMessageModel


@admin.register(ContactMessageModel)
class ContactMessageAdmin(ModelAdmin):
    list_display = (
        "sender_summary",
        "message_preview",
        "read_status",
        "received_at",
    )
    list_filter = ("is_read", "created_at")
    search_fields = ("message", "user__phone")
    list_select_related = ("user",)
    ordering = ("is_read", "-created_at")
    list_per_page = 30
    readonly_fields = ("user", "message", "received_at", "is_read", "read_at_jalali")
    fieldsets = (
        (
            _("Message information"),
            {
                "fields": (
                    "user",
                    "message",
                    "received_at",
                ),
            },
        ),
        (
            _("Reading status"),
            {
                "fields": (
                    "is_read",
                    "read_at_jalali",
                ),
            },
        ),
    )
    actions = ("mark_as_read", "mark_as_unread")

    @display(header=True, description=_("Sender"))
    def sender_summary(self, obj):
        if obj.user is None:
            return [_("Deleted account"), None]
        return [
            obj.user.get_full_name() or obj.user.phone,
            obj.user.email or obj.user.phone,
        ]

    @display(description=_("Message"), ordering="message")
    def message_preview(self, obj):
        return Truncator(obj.message).chars(80)

    @display(description=_("Status"), ordering="is_read", label={True: "success", False: "warning"})
    def read_status(self, obj):
        return obj.is_read, _("Read") if obj.is_read else _("Unread")

    @admin.display(description=_("Received at"), ordering="created_at")
    def received_at(self, obj):
        return datetime2jalali(obj.created_at).strftime("%Y/%m/%d - %H:%M")

    @admin.display(description=_("Read at"), ordering="read_at")
    def read_at_jalali(self, obj):
        if not obj.read_at:
            return "-"
        return datetime2jalali(obj.read_at).strftime("%Y/%m/%d - %H:%M")

    @admin.action(description=_("Mark selected messages as read"))
    def mark_as_read(self, request: HttpRequest, queryset: QuerySet):
        queryset.filter(is_read=False).update(is_read=True, read_at=timezone.now())

    @admin.action(description=_("Mark selected messages as unread"))
    def mark_as_unread(self, request: HttpRequest, queryset: QuerySet):
        queryset.filter(is_read=True).update(is_read=False, read_at=None)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        if request.method == "GET" and self.has_view_or_change_permission(request):
            self.get_queryset(request).filter(pk=object_id, is_read=False).update(is_read=True, read_at=timezone.now())
        return super().change_view(request, object_id, form_url, extra_context)

    def has_add_permission(self, request):
        return False


def unread_contact_messages_badge(request):
    if not request.user.is_authenticated or not request.user.has_perm("contact_app.view_contactmessage"):
        return None
    unread_count = ContactMessageModel.objects.filter(is_read=False).count()
    return unread_count or None