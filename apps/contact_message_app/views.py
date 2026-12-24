from django.views.generic import TemplateView
from .forms import ContactMessageForm
from django.views import View
from django.http import JsonResponse
from django.utils.translation import gettext as _


class ContactPageView(TemplateView):
    template_name = "contact_app/contact_message.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = ContactMessageForm()
        return context


class ContactMessageCreateView(View):
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"message": _("You must sign in before sending a message")}, status=401)
        form = ContactMessageForm(request.POST)
        if not form.is_valid():
            return JsonResponse({"message": form.errors['message']}, status=400)
        contact_message = form.save(commit=False)
        contact_message.user = request.user
        contact_message.save()
        return JsonResponse({"message": _("Your message has been sent successfully")}, status=201)