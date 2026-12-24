import time
from django.conf import settings
from django.shortcuts import redirect
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.contrib.auth import login, logout, get_user_model
from django.views.generic import TemplateView
from .forms import PhoneNumberForm, OTPForm
from .mixins import AnonymousOnlyJsonMixin, RedirectAuthenticatedMixin
from django.shortcuts import render
from django.utils.translation import gettext as _
from django.views import View
from core.exceptions import OtpRateLimited, OtpUnavailable, OtpDeliveryFailed, OtpInvalidCode, OtpChallengeExpired, OtpAttemptsExceeded, OtpResendLimitReached
from core.decorators.rate_limit_decorator import rate_limit
from core.services.otp_service import otp_service
from core.network import get_client_ip
from django.http import HttpRequest
from django.contrib import messages

MESSAGES = {
    "invalid_input": _("The submitted data is invalid"),
    "invalid_code": _("The code is incorrect."),
    "challenge_expired": _("The code has expired. Please request a new one."),
    "attempts_exceeded": _("Too many wrong attempts. Please request a new code."),
    "resend_limit_reached": _("You cannot resend the code anymore. Please start again."),
    "delivery_failed": _("Sending the SMS failed. Please try again shortly."),
    "service_unavailable": _("The service is temporarily unavailable. Please try again shortly."),
    "login_not_allowed": _("This account cannot sign in with an SMS code."),
    "rate_limited": _("Too many requests. Please try again later."),
}

class LoginPageView(RedirectAuthenticatedMixin, TemplateView):
    template_name = "auth_app/login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = PhoneNumberForm()
        return context

@method_decorator(never_cache, name="dispatch")
class OTPPageView(RedirectAuthenticatedMixin, TemplateView):
    template_name = "auth_app/otp.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.session.get("auth_challenge_id"):
            return redirect("auth:login")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        resend_at = self.request.session.get("otp_resend_at", 0)
        remaining_seconds = max(0, resend_at - int(time.time()))
        context["form"] = OTPForm()
        context["phone"] = self.request.session.get("auth_phone")
        context["resend_after"] = remaining_seconds
        return context


@method_decorator([rate_limit("auth.route.otp_request", "10/m", methods=["POST"]), never_cache], name="dispatch")
class OtpRequestView(AnonymousOnlyJsonMixin, View):
    http_method_names = ['post']

    def post(self, request: HttpRequest):
        form = PhoneNumberForm(request.POST)
        if not form.is_valid():
            return render(request, 'auth_app/login.html', {'form': form})
        phone = form.cleaned_data["phone"]
        try:
            otp_challenge = otp_service.request_code(phone=phone, ip=get_client_ip(request))
        except (OtpDeliveryFailed, OtpUnavailable, OtpRateLimited) as exc:
            form.add_error(None, MESSAGES[exc.code])
            return render(request, 'auth_app/login.html', {'form': form})
        request.session["auth_challenge_id"] = otp_challenge.id
        request.session["auth_phone"] = phone
        request.session["otp_resend_at"] = int(time.time()) + otp_challenge.resend_after
        return redirect("auth:otp")


@method_decorator([rate_limit("auth.route.otp_verify", "10/m", methods=["POST"]), never_cache], name="dispatch")
class OtpVerifyView(AnonymousOnlyJsonMixin, View):
    http_method_names = ['post']

    def post(self, request: HttpRequest):
        challenge_id = request.session.get("auth_challenge_id")
        if not challenge_id:
            messages.warning(request,_("نشست تایید هویت شما منقضی شده است. لطفاً مجدداً شماره موبایل خود را وارد کنید."))
            return redirect("auth:login")
        form = OTPForm(request.POST)
        if not form.is_valid():
            first_error = str(next(iter(form.errors.values()))[0])
            messages.error(request, first_error)
            return redirect("auth:otp")
        data = form.cleaned_data
        try:
            phone = otp_service.verify_code(challenge_id=challenge_id, code=data["code"], ip=get_client_ip(request))
        except (OtpChallengeExpired, OtpAttemptsExceeded) as exc:
            request.session.pop("auth_challenge_id", None)
            request.session.pop("auth_phone", None)
            request.session.pop("otp_resend_at", None)
            messages.error(request, MESSAGES[exc.code])
            return redirect("auth:login")
        except (OtpInvalidCode, OtpRateLimited, OtpUnavailable) as exc:
            messages.error(request, MESSAGES[exc.code])
            return redirect("auth:otp")
        user, created = get_user_model().objects.get_or_create(phone=phone, defaults={"is_active": True})
        if created:
            user.set_unusable_password()
            user.save()
        request.session.pop("auth_challenge_id", None)
        request.session.pop("auth_phone", None)
        request.session.pop("otp_resend_at", None)
        privileged = user.is_staff or user.is_superuser
        if not user.is_active or (privileged and not getattr(settings, "ACCOUNT_OTP_ALLOW_STAFF", False)):
            messages.error(request, MESSAGES["login_not_allowed"])
            return redirect("auth:login")
        login(request, user)
        return redirect('main:home')


@method_decorator([rate_limit("auth.route.otp_resend", "10/m", methods=["POST"]), never_cache], name="dispatch")
class OtpResendView(AnonymousOnlyJsonMixin, View):
    http_method_names = ['post']

    def post(self, request: HttpRequest):
        challenge_id = request.session.get("auth_challenge_id")
        if not challenge_id:
            messages.warning(request, _("نشست تایید هویت شما منقضی شده است. لطفاً مجدداً شماره موبایل خود را وارد کنید."))
            return redirect("auth:login")
        try:
            otp_challenge = otp_service.resend_code(challenge_id=challenge_id, ip=get_client_ip(request))
        except OtpChallengeExpired as exc:
            request.session.pop("auth_challenge_id", None)
            request.session.pop("auth_phone", None)
            request.session.pop("otp_resend_at", None)
            messages.error(request, MESSAGES[exc.code])
            return redirect("auth:login")
        except (OtpRateLimited, OtpResendLimitReached, OtpDeliveryFailed, OtpUnavailable) as exc:
            messages.error(request, MESSAGES[exc.code])
            return redirect("auth:otp")
        request.session["auth_challenge_id"] = otp_challenge.id
        request.session["otp_resend_at"] = int(time.time()) + otp_challenge.resend_after
        messages.success(request, _("کد تایید جدید ارسال شد."))
        return redirect("auth:otp")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("main:home")