from apps.home_app.models import SiteSettingModel
from apps.product_app.models import GeneralCategoryModel
from apps.cart_app.cart_module import Cart
from django.core.cache import cache


def base_context(request):
    site_settings = SiteSettingModel.objects.last()
    general_categories = GeneralCategoryModel.objects.defer('image')
    cart = Cart(request)
    context = {
        'site_settings': site_settings,
        'general_categories': general_categories,
        'cart': cart
    }
    return context


# def base_context(request):
#     site_settings = cache.get_or_set(
#         "site_settings_last",
#         lambda: SiteSettingModel.objects.last(),
#         timeout=60 * 30,  # ۳۰ دقیقه
#     )
#     general_categories = cache.get_or_set(
#         "general_categories_list",
#         lambda: list(GeneralCategory.objects.defer("image")),
#         timeout=60 * 30,
#     )
#     return {
#         "site_settings": site_settings,
#         "general_categories": general_categories,
#         "cart": Cart(request),
#     }