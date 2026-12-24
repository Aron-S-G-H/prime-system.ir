from django.http import HttpRequest, HttpResponse, JsonResponse
from django.utils.translation import gettext as _


def wants_json(request: HttpRequest) -> bool:
    """True for AJAX callers (jQuery sets X-Requested-With; fetch() must set it)."""
    return (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or request.headers.get("accept", "").startswith("application/json")
    )


def rate_limited_response(request: HttpRequest, retry_after: int) -> HttpResponse:
    message = _("Too many requests. Please try again later.")
    if wants_json(request):
        response: HttpResponse = JsonResponse(
            {"ok": False, "error": "rate_limited", "message": message, "retry_after": retry_after},
            status=429,
        )
    else:
        response = HttpResponse(message, status=429, content_type="text/plain; charset=utf-8")
    response["Retry-After"] = str(retry_after)
    return response
