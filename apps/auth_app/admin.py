from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin, GroupAdmin as BaseGroupAdmin
from django.contrib.auth.models import Group
from django.utils.translation import gettext_lazy as _
from jalali_date import datetime2jalali
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.forms import AdminPasswordChangeForm
from .forms import CustomUserCreationForm, CustomUserChangeForm
from .models import CustomUserModel


@admin.register(CustomUserModel)
class CustomUserAdmin(BaseUserAdmin, ModelAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    change_password_form = AdminPasswordChangeForm
    list_display = ("user_heading", "account_status", "is_staff", "date_joined_jalali")
    list_filter = ("is_active", "is_staff", "date_joined")
    search_fields = ("phone", "first_name", "last_name")
    ordering = ("-date_joined",)
    date_hierarchy = "date_joined"
    list_per_page = 50
    readonly_fields = ("last_login", "date_joined")
    filter_horizontal = ("groups", "user_permissions")
    warn_unsaved_form = True
    list_fullwidth = True
    fieldsets = (
        (
            _("Account"),
            {
                "classes": ["tab"],
                "fields": (
                    "phone",
                    "password",
                ),
            },
        ),
        (
            _("Personal information"),
            {
                "classes": ["tab"],
                "fields": (
                    "first_name",
                    "last_name",
                ),
            },
        ),
        (
            _("Permissions"),
            {
                "classes": ["tab"],
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            _("Activity"),
            {
                "classes": ["tab"],
                "fields": (
                    "last_login",
                    "date_joined",
                ),
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ["wide"],
                "fields": (
                    "phone",
                    "first_name",
                    "last_name",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if request.user.is_superuser:
            return fieldsets
        return tuple(
            fieldset
            for fieldset in fieldsets
            if fieldset[0] != _("Permissions")
        )

    @display(header=True, description=_("User"))
    def user_heading(self, obj):
        full_name = obj.get_full_name().strip() or _("Unnamed user")
        initials = "".join(part[0] for part in full_name.split() if part)[:2]
        return [full_name, obj.phone, initials]

    @display(description=_("Status"), label=True)
    def account_status(self, obj):
        return _("Active") if obj.is_active else _("Inactive")

    @display(description=_("Date joined"), ordering="date_joined")
    def date_joined_jalali(self, obj):
        return datetime2jalali(obj.date_joined).strftime("%Y/%m/%d - %H:%M")

    @display(description=_("Last login"), ordering="last_login")
    def last_login_jalali(self, obj):
        if not obj.last_login:
            return "-"
        return datetime2jalali(obj.last_login).strftime("%Y/%m/%d - %H:%M")


admin.site.unregister(Group)


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass