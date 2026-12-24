import re
from django import forms
from django.utils.translation import gettext_lazy as _
from core.validators import normalize_digits
from core.fields.form_fields import PhoneNumberFormField, BootstrapErrorFormField, NameFormField


class CheckoutForm(BootstrapErrorFormField):
    first_name = NameFormField(
        label=_("First name"),
        widget_attrs={
            'id': 'floatingInputFname',
            "autocomplete": "given-name",
            'placeholder': _("First name"),
        }
    )
    last_name = NameFormField(
        label=_("Last name"),
        widget_attrs={
            'id': 'floatingInputLname',
            "autocomplete": "family-name",
            'placeholder': _("Last name"),
        }
    )

    phone = PhoneNumberFormField()
    email = forms.EmailField(
        label=_("email"),
        required=False,
        widget=forms.EmailInput(
            attrs={
                'placeholder': _('آدرس ایمیل (اختیاری)'),
                'id': 'email',
                "class": "form-control float-input text-start",
                "autocomplete": "email",
            }
        ),
    )
    state = NameFormField(
        label=_("Province"),
        widget_attrs={
            'placeholder': _("Province"),
            'id': 'state',
            "autocomplete": "address-level1",
        }
    )
    postal_code = forms.CharField(
        label=_("Postal code"),
        max_length=10,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control float-input",
                'placeholder': _("Postal code"),
                "autocomplete": "postal-code",
                "inputmode": "numeric",
                "id": "postal_code",
            }
        ),
    )
    address = forms.CharField(
        label=_("Address"),
        max_length=254,
        widget=forms.Textarea(
            attrs={
                "class": "form-control float-input",
                "rows": 4,
                "autocomplete": "street-address",
                "id": "floatingInputStreet"
            }
        ),
    )
    note = forms.CharField(
        label=_("Order note"),
        max_length=254,
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control float-input",
                "rows": 3,
                'id': 'floatingInputDesc',
            }
        ),
    )

    def clean_postal_code(self):
        postal_code = self.cleaned_data.get("postal_code", "")
        postal_code = normalize_digits(postal_code)
        if postal_code and not re.fullmatch(r"[0-9]{10}", postal_code):
            raise forms.ValidationError(_("Enter a valid 10-digit postal code"))
        return postal_code

    def clean_address(self):
        return self.cleaned_data["address"].strip()