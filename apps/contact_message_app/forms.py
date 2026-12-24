from django import forms
from django.utils.translation import gettext_lazy as _
from .models import ContactMessageModel


class ContactMessageForm(forms.ModelForm):
    message = forms.CharField(
        min_length=10,
        max_length=1000,
        strip=True,
        label=_("Your message"),
        widget=forms.Textarea(
            attrs={
                "placeholder": _("Write your message"),
                "rows": 5,
                "class": "form-control",
                "id": "floatingTextarea2",
                'style': 'height: 100px;'
            }
        ),
        error_messages={
            "required": _("Please enter your message."),
            "min_length": _("Your message must contain at least 10 characters."),
            "max_length": _("Your message cannot exceed 1000 characters."),
        },
    )

    class Meta:
        model = ContactMessageModel
        fields = ("message",)