from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from django.db import models
from unfold.decorators import display
from .models import GeneralCategoryModel, CategoryModel, ColorModel, Product, ProductImageModel, ProductAttributeValue, ProductAttribute, ProductComment
from django_json_widget.widgets import JSONEditorWidget
from django.utils.translation import gettext_lazy as _
from utils.formatters import format_admin_datetime



class CategoryHasIconFilter(admin.SimpleListFilter):
    title = 'has icon'
    parameter_name = 'has_icon'

    def lookups(self, request, model_admin):
        return ('Yes', 'Yes'), ('No', 'No')

    def queryset(self, request, queryset):
        if self.value() == 'Yes':
            return queryset.filter(icon__isnull=False).exclude(icon='')
        if self.value() == 'No':
            return queryset.filter(icon__isnull=True) | queryset.filter(icon='')
        return queryset


class CategoryParentFilter(admin.SimpleListFilter):
    title = "parent category"
    parameter_name = "parent_category_id__exact"

    def lookups(self, request, model_admin):
        category = CategoryModel.objects.filter(parent_category__isnull=True)
        return [(obj.id, obj.title) for obj in category]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(parent_category_id__exact=self.value())
        return queryset


@admin.register(GeneralCategoryModel)
class GeneralCategoryAdmin(ModelAdmin):
    list_display = ('title', 'english_title', 'image')


# @admin.register(CategoryModel)
# class CategoryAdmin(admin.ModelAdmin):
#     list_display = ('title', 'english_title', 'general_category', 'parent_category', 'has_icon')
#     list_filter = ('general_category', CategoryParentFilter, CategoryHasIconFilter)
#
#     def formfield_for_foreignkey(self, db_field, request, **kwargs):
#         if db_field.name == "parent_category":
#             kwargs["queryset"] = CategoryModel.objects.filter(parent_category__isnull=True)
#         return super(CategoryAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(ColorModel)
class ColorAdmin(ModelAdmin):
    list_display = ('title', 'hex_color')


class ProductImageInline(TabularInline):
    model = ProductImageModel
    extra = 1
    fields = ("image", "image_preview")
    readonly_fields = ("image_preview",)

    @display(description=_("Preview"))
    def image_preview(self, obj):
        if not obj.pk or not obj.image:
            return "-"
        return format_html(
            '<img src="{}" width="100" height="100" '
            'style="object-fit:contain;border-radius:6px;" />',
            obj.image.url,
        )


class ProductAttributeValueInline(TabularInline):
    model = ProductAttributeValue
    extra = 0
    autocomplete_fields = ("attribute",)


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    inlines = (ProductImageInline, ProductAttributeValueInline)
    readonly_fields = ('created_at_jalali', 'update_at_jalali')
    list_display = ('title', 'base_price', 'availability', 'second_hand', 'disable_order', 'quantity')
    list_filter = ('category', 'availability', 'color', 'second_hand')
    list_editable = ('availability', 'base_price', 'second_hand', 'disable_order', 'quantity')
    search_fields = ('title', 'english_name')
    filter_horizontal = ('color',)
    formfield_overrides = {
        models.JSONField: {'widget': JSONEditorWidget},
    }

    @admin.display(description='Created at', ordering='created_at')
    def created_at_jalali(self, obj):
        return format_admin_datetime(obj.created_at)

    @admin.display(description='Updated at', ordering='update_at')
    def update_at_jalali(self, obj):
        return format_admin_datetime(obj.update_at)

admin.site.register(ProductAttribute)


@admin.register(CategoryModel)
class CategoryAdmin(ModelAdmin):
    list_display = ("title", "english_title", "general_category", "parent_category")
    list_filter = ("general_category", CategoryParentFilter, CategoryHasIconFilter)

    search_fields = (
        "title",
        "english_title",
        "slug",
    )

    list_select_related = (
        "general_category",
        "parent_category",
    )

    autocomplete_fields = (
        "general_category",
        "parent_category",
    )


@admin.register(ProductComment)
class ProductCommentAdmin(ModelAdmin):
    list_display = ("product", "user", "rating", "created_at_display")
    list_filter = ("rating", "created_at")
    search_fields = (
        "product__title",
        "user__phone",
        "user__first_name",
        "user__last_name",
        "comment",
    )
    list_select_related = ("product", "user")
    readonly_fields = (
        "product",
        "user",
        "comment",
        "rating",
        "pros_cons",
        "created_at",
    )
    date_hierarchy = "created_at"
    list_per_page = 50
    list_fullwidth = True

    @display(description=_("created at"), ordering="created_at")
    def created_at_display(self, obj):
        return format_admin_datetime(obj.created_at)

    def has_add_permission(self, request):
        return False