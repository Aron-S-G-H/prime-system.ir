from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, StackedInline
from unfold.decorators import action, display
from .models import BlogCategory, BlogComment, BlogCoverImage, BlogPost, BlogTag
from utils.formatters import format_admin_datetime


class BlogCoverImageInlineAdmin(StackedInline):
    model = BlogCoverImage
    extra = 0
    max_num = 1
    fields = ("image",)


@admin.register(BlogPost)
class BlogPostAdmin(ModelAdmin):
    inlines = [BlogCoverImageInlineAdmin]
    list_display = ("article_heading", "author", "category", "publication_status", "created_at_display")
    list_filter = ("is_published", "category", "created_at")
    search_fields = ("title", "english_title", "slug")
    autocomplete_fields = ("author", "category", "tags")
    readonly_fields = ("slug", "created_at")
    date_hierarchy = "created_at"
    list_per_page = 30
    list_fullwidth = True
    warn_unsaved_form = True
    actions_list = ["publish_selected", "unpublish_selected"]
    fieldsets = (
        (
            _("article content"),
            {
                "classes": ["tab"],
                "fields": (
                    "title",
                    "english_title",
                    "slug",
                    "content",
                ),
            },
        ),
        (
            _("publication"),
            {
                "classes": ["tab"],
                "fields": (
                    "author",
                    "category",
                    "tags",
                    "is_published",
                    "created_at"
                ),
            },
        ),
        (
            _("SEO"),
            {
                "classes": ["tab"],
                "fields": (
                    "meta_description",
                    "meta_title",
                ),
            },
        ),
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "author":
            kwargs["queryset"] = get_user_model().objects.filter(is_staff=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    @display(header=True, description=_("article"))
    def article_heading(self, obj):
        return [obj.title, obj.english_title]

    @display(description=_("publication status"), label={_("published"): "success", _("draft"): "warning"})
    def publication_status(self, obj):
        return _("published") if obj.is_published else _("Draft")

    @display(description=_("created at"), ordering="created_at")
    def created_at_display(self, obj):
        return format_admin_datetime(obj.created_at)

    @action(description=_("publish selected articles"), icon="publish", permissions=["blog_app.change_blogpost"])
    def publish_selected(self, request, queryset):
        count = queryset.update(is_published=True)
        self.message_user(request, _("%(count)s articles published.") % {"count": count})

    @action(description=_("unpublish selected articles"), icon="visibility_off", permissions=["blog_app.change_blogpost"])
    def unpublish_selected(self, request, queryset):
        count = queryset.update(is_published=False)
        self.message_user(request, _("%(count)s articles unpublished.") % {"count": count})


@admin.register(BlogTag)
class BlogTagAdmin(ModelAdmin):
    list_display = ("title", "english_title", "slug")
    search_fields = ("title", "english_title", "slug")
    readonly_fields = ("slug",)
    list_per_page = 50


@admin.register(BlogCategory)
class BlogCategoryAdmin(ModelAdmin):
    list_display = ("title", "english_title", "post_count")
    search_fields = ("title", "english_title", "slug")
    readonly_fields = ("slug",)
    list_per_page = 50

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(post_count=Count("blogs", filter=Q(blogs__is_published=True)))

    @admin.display(description=_("published articles"), ordering="post_count")
    def post_count(self, obj):
        return obj.post_count


@admin.register(BlogComment)
class BlogCommentAdmin(ModelAdmin):
    list_display = ("blog", "user", "rating", "created_at_display")
    list_filter = ("rating", "created_at")
    search_fields = ("comment", "blog__title","user__phone", "user__first_name", "user__last_name")
    list_select_related = ("blog", "user")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    list_per_page = 50
    list_fullwidth = True

    @display(description=_("created at"), ordering="created_at")
    def created_at_display(self, obj):
        return format_admin_datetime(obj.created_at)

    def has_add_permission(self, request):
        return False