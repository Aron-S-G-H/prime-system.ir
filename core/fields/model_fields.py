from django.db import models
from django_prose_editor.fields import ProseEditorField
from core.validators import PhoneNumberValidator, normalize_digits
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from core.validators import FileSizeValidator
from django.core.validators import FileExtensionValidator


class PhoneNumberModelField(models.CharField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("max_length", 11)
        kwargs.setdefault("verbose_name", _('phone number'))
        kwargs.setdefault("help_text", _('11 digits'))
        super().__init__(*args, **kwargs)
        if not any(isinstance(v, PhoneNumberValidator) for v in self.validators):
            self.validators.append(PhoneNumberValidator())

    def to_python(self, value: str | None) -> str | None:
        value = super().to_python(value)
        if value:
            return normalize_digits(value)
        return value


class TitleModelField(models.CharField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("max_length", 100)
        kwargs.setdefault("unique", True)
        kwargs.setdefault("verbose_name", _("title"))
        kwargs.setdefault(
            "help_text",
            _("%(max_length)s character") % {"max_length": kwargs["max_length"]},
        )
        super().__init__(*args, **kwargs)


class SlugModelField(models.SlugField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("verbose_name", _("slug"))
        kwargs.setdefault("max_length", 124)
        kwargs.setdefault("unique", True)
        kwargs.setdefault("blank", True)
        kwargs.setdefault("allow_unicode", True)
        super().__init__(*args, **kwargs)


class ImageModelField(models.ImageField):
    DEFAULT_EXTENSIONS = ["png", "jpg", "jpeg", "webp"]

    def __init__(self, *args, allowed_extensions: list[str] | None = None, max_size_mb: int | None = None, **kwargs):
        self.allowed_extensions = allowed_extensions or self.DEFAULT_EXTENSIONS
        self.max_size_mb = max_size_mb or getattr(settings, "IMAGE_UPLOAD_MAX_MEMORY_SIZE", 5)
        super().__init__(*args, **kwargs)
        if not any(isinstance(v, FileExtensionValidator) for v in self.validators):
            self.validators.append(FileExtensionValidator(allowed_extensions=self.allowed_extensions))

        if not any(isinstance(v, FileSizeValidator) for v in self.validators):
            self.validators.append(FileSizeValidator(self.max_size_mb))

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        if self.allowed_extensions != self.DEFAULT_EXTENSIONS:
            kwargs["allowed_extensions"] = self.allowed_extensions
        kwargs["max_size_mb"] = self.max_size_mb
        return name, path, args, kwargs


class FileModelField(models.FileField):
    DEFAULT_EXTENSIONS = ['png', 'jpg', 'jpeg', 'pdf', 'svg']

    def __init__(self, *args, allowed_extensions: list[str] | None = None, max_size_mb: int | None = None, **kwargs):
        self.allowed_extensions = allowed_extensions or self.DEFAULT_EXTENSIONS
        self.max_size_mb = max_size_mb or getattr(settings, "FILE_UPLOAD_MAX_MEMORY_SIZE", 10)
        kwargs.setdefault("upload_to", 'uploaded_files')
        kwargs.setdefault("verbose_name", _('file'))
        kwargs.setdefault("help_text", _('allowed extensions are png, jpg, jpeg, pdf, svg'))
        super().__init__(*args, **kwargs)
        if not any(isinstance(v, FileExtensionValidator) for v in self.validators):
            self.validators.append(FileExtensionValidator(allowed_extensions=self.allowed_extensions))

        if not any(isinstance(v, FileSizeValidator) for v in self.validators):
            self.validators.append(FileSizeValidator(self.max_size_mb))

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        if self.allowed_extensions != self.DEFAULT_EXTENSIONS:
            kwargs["allowed_extensions"] = self.allowed_extensions
        kwargs["max_size_mb"] = self.max_size_mb
        return name, path, args, kwargs


class EditorModelField(ProseEditorField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("verbose_name", _("content"))
        kwargs.setdefault("sanitize", True)
        kwargs.setdefault("extensions", settings.PROSE_EDITOR_FULL)
        super().__init__(*args, **kwargs)


class CreatedAtModelField(models.DateTimeField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("verbose_name", _("created at"))
        kwargs.setdefault("auto_now_add", True)
        super().__init__(*args, **kwargs)