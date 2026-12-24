import logging
from pathlib import Path
import os
from decouple import config
from django.utils.translation import gettext_lazy as _
from .confs import PROSE_EDITOR_FULL, UNFOLD, LOGGING

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')

DEBUG = True

ALLOWED_HOSTS = []

INSTALLED_APPS = [
    'unfold',
    'unfold.contrib.filters',
    'unfold.contrib.forms',
    'unfold.contrib.inlines',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sites',
    'django.contrib.sitemaps',
    # Third party
    'django_cleanup.apps.CleanupConfig',
    'rest_framework',
    'jalali_date',
    'django_prose_editor',
    'hitcount',
    'colorfield',
    'django_json_widget',
    'django_render_partial',
    # My app
    'apps.auth_app.apps.AccountAppConfig',
    'apps.blog_app.apps.BlogAppConfig',
    'apps.home_app.apps.HomeAppConfig',
    'apps.product_app.apps.ProductAppConfig',
    'apps.contact_message_app.apps.ContactAppConfig',
    'apps.cart_app.apps.CartAppConfig',
    'apps.paymentGateway_app.apps.PaymentgatewayAppConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'core.middlewares.GlobalRateLimitMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'PrimeSystem.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR, 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.base_context',
                'django.template.context_processors.i18n'
            ],
        },
    },
]

WSGI_APPLICATION = 'PrimeSystem.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'fa'
LANGUAGES = [
    ('fa', _('farsi')),
    ('en', _('english')),
]
LOCALE_PATHS = [BASE_DIR / 'locale']
USE_I18N = True
USE_L10N = True
USE_TZ = True
TIME_ZONE = 'Asia/Tehran'
SITE_ID = 1

STATIC_URL = 'static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'assets')]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
MEDIA_URL = 'media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTH_USER_MODEL = 'auth_app.CustomUserModel'
LOGIN_URL =  'auth:login'

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://localhost:6379/1",
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    },
    # Counters and OTP challenges live in their own logical DB so that
    # cache.clear() on "default" can never wipe security state.
    "security": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": config("REDIS_SECURITY_URL", default="redis://localhost:6379/2"),
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    },
}

CELERY_TIMEZONE = "Asia/Tehran"
CELERY_ENABLE_UTC = True
CELERY_BROKER_URL = 'redis://localhost:6379'
CELERY_RESULT_BACKEND = 'redis://localhost:6379'

RSI_PUBLIC_KEY = os.path.join(BASE_DIR, '0060546281.txt')

REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'apps.product_app.pagination.CustomPagination',
    'PAGE_SIZE': 100,
}

SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_SAMESITE = None
SESSION_COOKIE_AGE = 345600  # 4 days
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

MAX_IMAGE_UPLOAD_SIZE_MB = 5
MAX_FILE_UPLOAD_SIZE_MB = 10

OTP_TTL = 180
OTP_LENGTH = 5
OTP_MAX_ATTEMPTS = 5
OTP_MAX_RESEND = 3
OTP_RESEND_COOLDOWN = 120
OTP_SEND_IP = "30/h"
OTP_SEND_PHONE_HOUR = "5/h"
OTP_SEND_PHONE_DAY = "10/d"
OTP_SEND_GLOBAL = "1000/h"
OTP_VERIFY_IP = "60/10m"

GLOBAL_RATE_LIMIT = {
    "ENABLED": True,
    "RATE": "60/m",
    "EXEMPT_PATH_PREFIXES": ("/static/", "/media/"),
}
RATE_LIMIT_CACHE_ALIAS = "security"
REDIS_KEY_PREFIX = "prime"
ACCOUNT_OTP_ALLOW_STAFF = False   # staff/superusers must use the password login at /admin/

# SMS SETTINGS
from .confs.kavenegar_settings import *

# EMAIL SETTINGS
from .confs.email_settings import *
