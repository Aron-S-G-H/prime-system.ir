import os
from django.contrib import admin
from unfold.admin import ModelAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from unfold.widgets import UnfoldAdminTextareaWidget
from django.shortcuts import redirect
from django.urls import reverse
from .models import SliderBannerModel, SquareBannerModel, RectangleBannerModel, SiteSettingModel, CompanyLogoModel, FileUploadModel


@admin.register(SliderBannerModel)
class SliderBannerAdmin(ModelAdmin):
    list_display = ('image_preview', 'url', 'is_visible')
    list_editable = ('is_visible', 'url')
    warn_unsaved_form = True

    @admin.display(description=_("image preview"))
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="250" alt="slider banner"/>', obj.image.url)
        return '—'


@admin.register(SquareBannerModel)
class SquareBannerAdmin(ModelAdmin):
    list_display = ('image_preview', 'url', 'is_visible')
    list_editable = ('is_visible', 'url')
    warn_unsaved_form = True

    @admin.display(description=_("image preview"))
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="100" alt="slider banner"/>', obj.image.url)
        return '—'


@admin.register(RectangleBannerModel)
class RectangleBannerAdmin(ModelAdmin):
    list_display = ('image_preview', 'url', 'is_visible')
    list_editable = ('is_visible', 'url')
    warn_unsaved_form = True

    @admin.display(description=_("image preview"))
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="160" alt="slider banner"/>', obj.image.url)
        return '—'


@admin.register(SiteSettingModel)
class SiteSettingAdmin(ModelAdmin):
    warn_unsaved_form = True

    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'address':
            kwargs['widget'] = UnfoldAdminTextareaWidget(attrs={'rows': 2})
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def changelist_view(self, request, extra_context=None):
        obj = self.model.load()
        url = reverse(
            f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_change",
            args=[obj.pk],
        )
        return redirect(url)


@admin.register(CompanyLogoModel)
class CompanyLogoAdmin(ModelAdmin):
    list_display = ('company_name', 'image_preview')

    @admin.display(description=_("image preview"))
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="100" alt="slider banner"/>', obj.image.url)
        return '—'


@admin.register(FileUploadModel)
class FileUploadAdmin(ModelAdmin):
    list_display = ('file_name', 'absolute_url')
    readonly_fields = ('absolute_url',)

    @admin.display(description=_('file name'))
    def file_name(self, obj: FileUploadModel) -> str:
        if obj.file:
            return os.path.basename(obj.file.name)
        return '-'

    @admin.display(description=_('full url'))
    def absolute_url(self, obj: FileUploadModel) -> str:
        if obj.file:
            return format_html(
                '<a href="{}" target="_blank" class="text-primary-600 underline">{}</a>',
                obj.file.url,
                obj.file.url,
            )
        return '-'