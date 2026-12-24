from django import forms
from django.utils.translation import gettext_lazy as _
from core.validators import PhoneNumberValidator, normalize_digits, NameValidator


class BootstrapErrorFormField(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in self.errors:
            if field_name in self.fields:
                widget = self.fields[field_name].widget
                current_classes = widget.attrs.get("class", "")
                widget.attrs["class"] = f"{current_classes} is-invalid".strip()


class PhoneNumberFormField(forms.CharField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("max_length", 11)
        kwargs.setdefault("label", _("phone number"))
        kwargs.setdefault(
            "error_messages",
            {
                "required": _("لطفاً شماره موبایل را وارد کنید"),
                "max_length": _("شماره موبایل نباید بیشتر از ۱۱ رقم باشد"),
            },
        )
        validators = list(kwargs.get("validators", []))
        validators.append(PhoneNumberValidator())
        kwargs["validators"] = validators

        default_attrs = {
            "type": "tel",
            "inputmode": "numeric",
            "pattern": "[0-9۰-۹]*",
            "maxlength": "11",
            "autocomplete": "tel",
            "dir": "ltr",
            "placeholder": _("phone number"),
            "class": "form-control float-input",
            "oninput": "this.value = this.value.replace(/[^0-9۰-۹]/g, '');",
        }
        custom_attrs = kwargs.pop("widget_attrs", {})
        default_attrs.update(custom_attrs)
        kwargs.setdefault("widget", forms.TextInput(attrs=default_attrs))
        super().__init__(*args, **kwargs)

    def to_python(self, value):
        value = super().to_python(value)
        if not value:
            return value
        return normalize_digits(value)


class NameFormField(forms.CharField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("max_length", 64)
        kwargs.setdefault("min_length", 2)
        kwargs.setdefault(
            "error_messages",
            {
                "required": _("وارد کردن این فیلد الزامی است."),
                "min_length": _("حداقل ۲ کاراکتر وارد کنید."),
                "max_length": _("حداکثر ۶۴ کاراکتر مجاز است."),
            },
        )

        validators = list(kwargs.get("validators", []))
        validators.append(NameValidator())
        kwargs["validators"] = validators

        default_attrs = {
            "type": "text",
            "inputmode": "text",
            "maxlength": "64",
            "minlength": "2",
            "autocapitalize": "words",  # حروف اول اسامی انگلیسی را در موبایل بزرگ می‌کند
            "spellcheck": "false",      # جلوگیری از خط قرمز املایی مرورگر روی اسم افراد
            "class": "form-control float-input",
            "oninput": r"this.value = this.value.replace(/[^a-zA-Zآ-یپچژگکھیءئؤأإة\s\u200c-]/g, '');",
        }

        extra_classes = kwargs.pop("extra_classes", "")
        if extra_classes:
            default_attrs["class"] = f"{default_attrs['class']} {extra_classes}".strip()

        custom_attrs = kwargs.pop("widget_attrs", {})
        default_attrs.update(custom_attrs)

        kwargs.setdefault("widget", forms.TextInput(attrs=default_attrs))
        super().__init__(*args, **kwargs)