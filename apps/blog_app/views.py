from django.db.models.aggregates import Count, Avg
from django.db.models.query import Prefetch
from django.db.models.query_utils import Q
from django.utils.decorators import method_decorator
from django.views.generic import ListView
from hitcount.views import HitCountDetailView
from .models import BlogPost, BlogTag, BlogCategory, BlogComment
from django.http import JsonResponse, HttpRequest
from .forms import BlogCommentForm
from django.utils.translation import gettext_lazy as _
from core.decorators.rate_limit_decorator import rate_limit

class BlogListView(ListView):
    model = BlogPost
    template_name = "blog_app/blog.html"
    context_object_name = "blog_list"
    paginate_by = 9

    def get_queryset(self):
        queryset = (BlogPost.objects.filter(is_published=True)
            .select_related("author", "category", "cover_image")
            .defer("content", "meta_description", "meta_title")
            .annotate(comment_count=Count("comments", distinct=True))
            .order_by("-created_at")
        )
        search_query = self.request.GET.get("search", "").strip()
        category_slug = self.request.GET.get("category", "").strip()
        tag_slug = self.request.GET.get("tag", "").strip()
        if search_query:
            queryset = queryset.filter(Q(title__icontains=search_query) | Q(english_title__icontains=search_query))
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        if tag_slug:
            queryset = queryset.filter(tags__slug=tag_slug).distinct()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        categories = (BlogCategory.objects.annotate(published_post_count=Count("blogs", filter=Q(blogs__is_published=True)))
            .filter(published_post_count__gt=0)
            .order_by("name")
        )
        tags = (BlogTag.objects.annotate(published_post_count=Count("blogs", filter=Q(blogs__is_published=True)))
            .filter(published_post_count__gt=0)
            .order_by("name")
        )
        query_params = self.request.GET.copy()
        query_params.pop("page", None)
        context.update(
            {
                "blog_categories": categories,
                "blog_tags": tags,
                "search_query": self.request.GET.get("search", ""),
                "selected_category": self.request.GET.get("category", ""),
                "selected_tag": self.request.GET.get("tag", ""),
                "pagination_query": query_params.urlencode(),
            }
        )

        return context


class BlogDetailView(HitCountDetailView):
    model = BlogPost
    context_object_name = "blog"
    template_name = "blog_app/blog-detail.html"
    slug_field = "slug"
    slug_url_kwarg = "slug"
    count_hit = True

    def get_queryset(self):
        comments = BlogComment.objects.select_related("user").order_by('-created_at')
        return (BlogPost.objects.filter(is_published=True)
            .select_related("author", "category", "cover_image")
            .annotate(
                comment_count=Count("comments", distinct=True),
                rating_average=Avg("comments__rating", filter=Q(comments__rating__gt=0)),
            )
            .prefetch_related("tags", Prefetch("comments", queryset=comments, to_attr="root_comments"))
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        related_blogs = (BlogPost.objects.filter(is_published=True).exclude(pk=self.object.pk)
            .select_related("category", "cover_image")
            .order_by("-created_at")[:5]
        )
        context.update(
            {
                "related_blogs": related_blogs,
                "rating_range": range(5, 0, -1),
            }
        )
        return context

    @method_decorator(rate_limit("blog.comment", "10/m"))
    def post(self, request: HttpRequest, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"message": _("you must be signed in to submit a comment")}, status=401)
        self.object = self.get_object()
        comment_instance = BlogComment(blog=self.object, user=request.user)
        form = BlogCommentForm(request.POST, instance=comment_instance)
        if not form.is_valid():
            return JsonResponse({
                "message": _("Please check your comment."),
                "errors": form.errors.get_json_data()},
                status=400,
            )
        form.save()
        return JsonResponse({"message": _("Your comment has been submitted for review" )}, status=201)