from django.templatetags.static import static
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _


UNFOLD = {
    # ======================
    # Branding / Site Info
    # ======================
    "SITE_TITLE": "Prime System",
    "SITE_HEADER": "Prime System",
    "SITE_SUBHEADER": _("پنل مدیریت"),
    # "SITE_VERSION": "1.0.0",
    "SITE_URL": "/",
    "SITE_SYMBOL": "settings",  # آیکون Material Icons (اختیاری)

    # لوگو و آیکون
    "SITE_LOGO": lambda request: static("image/prs.png"),
    "SITE_ICON": {
        "light": lambda request: static("image/prs.png"),
        "dark": lambda request: static("image/prs.png"),  # اگر نسخه دارک داری
    },

    # ======================
    # نمایش گزینه‌ها
    # ======================
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": True,
    "SHOW_LANGUAGES": True,
    "SHOW_BACK_BUTTON": True,
    "SHOW_UI_WARNINGS": False,  # فقط در محیط توسعه True کن

    # ======================
    # Command Palette (جستجوی سریع)
    # ======================
    "COMMAND": {
        "search_models": True,       # جستجو در مدل‌ها
        "show_history": True,        # نمایش تاریخچه جستجو
        # "search_callback": None,   # در صورت نیاز callback سفارشی
    },

    # ======================
    # Sidebar
    # ======================
    "SIDEBAR": {
        "show_search": True,                 # جستجو داخل سایدبار
        "show_all_applications": False,      # نمایش همه اپ‌ها در دراپ‌داون
        "navigation": [
            {
                "title": _("Customer Support"),
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": _("Contact messages"),
                        "icon": "mark_email_unread",
                        "link": reverse_lazy(
                            "admin:contact_message_app_contactmessagemodel_changelist"
                        ),
                        "badge": (
                            "apps.contact_message_app.admin."
                            "unread_contact_messages_badge"
                        ),
                        "badge_variant": "warning",
                    },
                ],
            },
            # می‌تونی گروه‌های بیشتری اضافه کنی
        ],
    },

    # ======================
    # Tabs (تب‌های مدل)
    # ======================
    # "TABS": [
    #     # مثال:
    #     # {
    #     #     "models": ["accounts.customusermodel"],
    #     #     "items": [
    #     #         {
    #     #             "title": _("همه کاربران"),
    #     #             "link": reverse_lazy("admin:accounts_customusermodel_changelist"),
    #     #         },
    #     #         {
    #     #             "title": _("کاربران فعال"),
    #     #             "link": reverse_lazy("admin:accounts_customusermodel_changelist") + "?is_active__exact=1",
    #     #         },
    #     #     ],
    #     # },
    # ],

    # ======================
    # Login Page
    # ======================
    "LOGIN": {
        # "image": lambda request: static("image/login-bg.jpg"),
        "redirect_after": lambda request: reverse_lazy("admin:index"),
    },

    # ======================
    # رنگ‌ها (اختیاری - اگر بخوای برندینگ خاص داشته باشی)
    # ======================
    # "COLORS": {
    #     "primary": {
    #         "50": "250 245 255",
    #         "100": "243 232 255",
    #         "200": "233 213 255",
    #         "300": "216 180 254",
    #         "400": "192 132 252",
    #         "500": "168 85 247",
    #         "600": "147 51 234",
    #         "700": "126 34 206",
    #         "800": "107 33 168",
    #         "900": "88 28 135",
    #     },
    # },

    # ======================
    # استایل و اسکریپت سفارشی
    # ======================
    # "STYLES": [
    #     # lambda request: static("css/custom-admin.css"),
    # ],
    # "SCRIPTS": [
    #     # lambda request: static("js/custom-admin.js"),
    # ],

    # ======================
    # Environment badge (مثلاً Development / Production)
    # ======================
    # "ENVIRONMENT": "Development",  # یا تابع
    # "ENVIRONMENT_TITLE_PREFIX": "[DEV]",
}