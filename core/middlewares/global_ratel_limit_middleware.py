from django.conf import settings
from django.core.exceptions import MiddlewareNotUsed
from django.utils.deprecation import MiddlewareMixin
from core.ratelimit import RateLimit, hit, RateLimitRule, rate_limited_response
from core.network import get_client_ip


class GlobalRateLimitMiddleware(MiddlewareMixin):
    def __init__(self, get_response):
        config = getattr(settings, "GLOBAL_RATE_LIMIT", {})
        if not config.get("ENABLED", True):
            raise MiddlewareNotUsed
        super().__init__(get_response)
        self.rate = RateLimit.parse(config.get("RATE", "60/m"))
        self.exempt_prefixes = tuple(config.get("EXEMPT_PATH_PREFIXES", ("/static/", "/media/")))

    def process_request(self, request):
        if request.path_info.startswith(self.exempt_prefixes):
            return None
        result = hit([RateLimitRule("global", get_client_ip(request), self.rate)])
        if not result.allowed:
            return rate_limited_response(request, result.retry_after)
        return None