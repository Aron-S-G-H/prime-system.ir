from django.utils.translation import get_language
from django.utils import timezone
from jalali_date import datetime2jalali


def format_admin_datetime(value):
    if not value:
        return "-"
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    if get_language() == "fa":
        return datetime2jalali(value).strftime("%Y/%m/%d - %H:%M")
    return value.strftime("%Y-%m-%d %H:%M")