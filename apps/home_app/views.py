from typing import Any
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import SliderBannerModel, SquareBannerModel, RectangleBannerModel, CompanyLogoModel
from apps.product_app.models import CategoryModel, Product, ProductAttributeValue, ProductImageModel
from apps.blog_app.models import BlogPost
from django.db.models import Prefetch
from django.http import JsonResponse
import logging


LOGGER = logging.getLogger()


class HomeView(TemplateView):
    template_name = 'home_app/home.html'
    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        sales_products = Product.objects.prefetch_related(
            Prefetch('attributes', queryset=ProductAttributeValue.objects.select_related('attribute').all()),
            Prefetch('images', queryset=ProductImageModel.objects.only('image')),
        ).filter(
            availability=True, special_price__isnull=False
        ).defer('category', 'specification', 'color')

        laptops_products = Product.objects.prefetch_related(
            'color',
            Prefetch('images', queryset=ProductImageModel.objects.only('image')),
        ).filter(
            availability=True, category__general_category__english_title='laptop',
        ).defer('specification', 'description', 'category')[:8]

        mouse_keyboards_products = Product.objects.prefetch_related(
            'color',
            Prefetch('images', queryset=ProductImageModel.objects.only('image')),
        ).filter(
            availability=True, category__general_category__slug='keyboardandmouse',
        ).defer('specification', 'description', 'category')[:8]

        categories = CategoryModel.objects.filter(icon__isnull=False).exclude(icon='').select_related('parent_category', 'general_category')
        blog_posts = BlogPost.objects.filter(is_published=True).select_related('category', 'cover_image').defer('author', 'tags', 'content')[:8]
        context.update({
            'slider_banners': SliderBannerModel.objects.filter(is_visible=True),
            'square_banners': SquareBannerModel.objects.filter(is_visible=True).only('image', 'url').order_by('-id')[:4],
            'rectangle_banners': RectangleBannerModel.objects.filter(is_visible=True).only('image', 'url').order_by('-id')[:2],
            'company_logos': CompanyLogoModel.objects.all(),
            'sales_products': sales_products,
            'laptops_products': laptops_products,
            'mouse_keyboards_products': mouse_keyboards_products,
            'categories': categories,
            'blog_posts': blog_posts,
        })
        return context


class AboutView(TemplateView):
    template_name = 'home_app/about-us.html'


class DashboardView(LoginRequiredMixin, TemplateView):
    login_url = '/accounts/login'
    template_name = 'home_app/dashboard.html'


def countdown_end(request):
    if request.method == 'GET':
        try:
            product_id = request.GET.get('product_id')
            product = Product.objects.get(id=product_id)
            product.special_price = None
            product.special_price_time = None
            product.save()
            return JsonResponse({'status': 200, 'product_name': product.name})
        except Exception as e:
            LOGGER.error("Countdown Error => \n%s", e)
            return JsonResponse({'status': 400})
