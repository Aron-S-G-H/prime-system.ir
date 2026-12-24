from unfold.forms import UserChangeForm, UserCreationForm
from .models import CustomUserModel
from django import forms
from core.validators import normalize_digits, OTPCodeValidator
from core.fields.form_fields import PhoneNumberFormField, BootstrapErrorFormField
from django.utils.translation import gettext_lazy as _
from django.conf import settings


class CustomUserCreationForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    class Meta(UserCreationForm.Meta):
        model = CustomUserModel
        fields = ("phone", "first_name", "last_name")


class CustomUserChangeForm(UserChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    class Meta(UserChangeForm.Meta):
        model = CustomUserModel
        fields = "__all__"


class PhoneNumberForm(BootstrapErrorFormField):
    phone = PhoneNumberFormField()


class OTPForm(forms.Form):
    OTP_LENGTH = settings.OTP_LENGTH
    code = forms.CharField(
        required=True,
        max_length=OTP_LENGTH,
        min_length=OTP_LENGTH,
        validators=[OTPCodeValidator(length=OTP_LENGTH)],
        widget=forms.TextInput(
            attrs={
                'type': 'tel',
                'inputmode': 'numeric',
                'pattern': f'[0-9۰-۹]{{{OTP_LENGTH}}}',
                'maxlength': str(OTP_LENGTH),
                'autocomplete': 'one-time-code',
                'dir': 'ltr',
                'placeholder': _('verification code'),
                'class': 'form-control float-input text-center fw-bold send-code-input',
                'id': 'floatingInput',
                'autofocus': 'autofocus',
                'oninput': "this.value = this.value.replace(/[^0-9۰-۹]/g, '');",
            }
        ),
    )

    def clean_code(self) -> str:
        return normalize_digits(self.cleaned_data['code'])