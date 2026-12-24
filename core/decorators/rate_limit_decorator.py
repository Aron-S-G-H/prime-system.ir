from collections.abc import Callable, Iterable
from functools import wraps
from django.http import HttpRequest
from core.network import get_client_ip
from core.ratelimit.rate_limit import RateLimit
from core.ratelimit.backend import hit, RateLimitRule
from core.ratelimit.response import rate_limited_response

def rate_limit(
    scope: str,
    rate: str,
    *,
    key: Callable[[HttpRequest], str] = get_client_ip,
    methods: Iterable[str] | None = None,
    fail_open: bool = True,
):
    """
    Per-route limit, keyed by client IP unless ``key`` says otherwise.

    Function view:   @rate_limit("shop.search", "30/m")
    Class-based:     @method_decorator(rate_limit("account.login", "20/m", methods=("POST",)), name="dispatch")
    """
    limit = RateLimit.parse(rate)  # fail at import time on a typo
    only_methods = frozenset(m.upper() for m in methods) if methods else None

    def decorator(view):
        @wraps(view)
        def wrapper(request: HttpRequest, *args, **kwargs):
            if only_methods is None or request.method in only_methods:
                result = hit([RateLimitRule(scope, key(request), limit)], fail_open=fail_open)
                if not result.allowed:
                    return rate_limited_response(request, result.retry_after)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator