from typing import TYPE_CHECKING
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache

if TYPE_CHECKING:
    _Base = View
else:
    _Base = object

class AnonymousOnlyJsonMixin(_Base):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return JsonResponse({"error": "already authenticated"}, status=409)
        return super().dispatch(request, *args, **kwargs)

class RedirectAuthenticatedMixin(_Base):
    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("main:home")
        return super().dispatch(request, *args, **kwargs)