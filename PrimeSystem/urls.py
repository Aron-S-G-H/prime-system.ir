from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from PrimeSystem import settings
from .views import robots
from apps.product_app.sitemaps import ProductSiteMap
from apps.blog_app.sitemaps import BlogSiteMap
from apps.home_app.sitemaps import StaticSiteMap, FaviconSitemap
from django.contrib.sitemaps.views import sitemap
from apps.product_app.api import ProductApi


sitemaps = {
    'products': ProductSiteMap,
    'blogs': BlogSiteMap,
    'static': StaticSiteMap,
    "favicon": FaviconSitemap,
}

urlpatterns = [
    path('i18n/', include('django.conf.urls.i18n')),
    path('api/torob/products', ProductApi.as_view(), name='product_api'),
    path('robots.txt', robots, name="robots"),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
]
urlpatterns += i18n_patterns (
    path('admin/', admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
    path('', include('apps.home_app.urls')),
    path('auth/', include('apps.auth_app.urls')),
    path('blogs/', include('apps.blog_app.urls')),
    path('products/', include('apps.product_app.urls')),
    path('cart/', include('apps.cart_app.urls')),
    path('contact-us/', include('apps.contact_message_app.urls')),
    path('payment-gateway/', include('apps.paymentGateway_app.urls')),
    path('api/torob/products/', ProductApi.as_view(), name='product_api'),
    prefix_default_language=False,
)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

handler404 = "PrimeSystem.views.page_not_found_view"
