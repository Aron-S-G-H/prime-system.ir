from django.forms import ValidationError
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _
import re


@deconstructible
class FileSizeValidator:
    def __init__(self, max_size_mb: int):
        if max_size_mb <= 0:
            raise ValueError("max_size_mb must be greater than zero")
        self.max_size_mb = max_size_mb
        self.max_size_bytes = max_size_mb * 1024 * 1024

    def __call__(self, value):
        if value.size > self.max_size_bytes:
            raise ValidationError(
                _("file size must not exceed %(max_size)s MB"),
                code="file_too_large",
                params={"max_size": self.max_size_mb},
            )

    def __eq__(self, value: object) -> bool:
        if not isinstance(value, FileSizeValidator):
            return NotImplemented
        return self.max_size_mb == value.max_size_mb


@deconstructible
class PhoneNumberValidator:
    regex = re.compile(r"^09[0-9]{9}$")

    def __init__(self, message: str | None = None, code: str = "invalid_phone") -> None:
        self.message = message or _("Enter a valid 11-digit phone number starting with 09")
        self.code = code

    def __call__(self, value: str) -> None:
        normalized = normalize_digits(value)
        if not self.regex.match(normalized):
            raise ValidationError(self.message, code=self.code)

    def __eq__(self, value: object) -> bool:
        if not isinstance(value, PhoneNumberValidator):
            return NotImplemented
        return self.message == value.message and self.code == value.code


@deconstructible
class OTPCodeValidator:
    def __init__(self, length: int = 5, message: str | None = None, code: str = "invalid_otp") -> None:
        self.length = length
        self.regex = re.compile(rf"^[0-9]{{{length}}}$")
        self.message = message or _("Enter a valid %(length)s-digit verification code.") % {"length": length}
        self.code = code

    def __call__(self, value: str) -> None:
        normalized = normalize_digits(value)
        if not self.regex.match(normalized):
            raise ValidationError(self.message, code=self.code)

    def __eq__(self, value: object) -> bool:
        if not isinstance(value, OTPCodeValidator):
            return NotImplemented
        return self.length == value.length and self.message == value.message and self.code == value.code


@deconstructible
class NameValidator:
    regex = re.compile(r"^[a-zA-Zآ-یپچژگکھیءئؤأإة\s\u200c-]+$")
    def __init__(self, message: str | None = None, code: str = "invalid_name") -> None:
        self.message = message or _(
            "فقط حروف فارسی یا انگلیسی مجاز است. وارد کردن عدد و کاراکتر خاص مجاز نیست"
        )
        self.code = code

    def __call__(self, value: str) -> None:
        cleaned = " ".join(value.split())  # حذف فاصله‌های اضافه ابتدا، انتها و بین کلمات
        if len(cleaned) < 2 or not self.regex.match(cleaned):
            raise ValidationError(self.message, code=self.code)

    def __eq__(self, value: object) -> bool:
        if not isinstance(value, NameValidator):
            return NotImplemented
        return self.message == value.message and self.code == value.code

PERSIAN_ARABIC_TO_ENGLISH = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
def normalize_digits(value: str) -> str:
    return value.strip().translate(PERSIAN_ARABIC_TO_ENGLISH)