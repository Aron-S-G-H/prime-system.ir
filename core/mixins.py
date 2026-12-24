from django.db import models
from django.utils.translation import gettext_lazy as _
from django.template.defaultfilters import truncatechars
from django.utils.html import strip_tags
from .fields.model_fields import TitleModelField, CreatedAtModelField


class SeoMixin(models.Model):
    meta_title = TitleModelField(
        verbose_name=_("meta title"),
        max_length=70,
        blank=True,
        unique=False,
    )
    meta_description = TitleModelField(
        verbose_name=_("meta description"),
        max_length=160,
        blank=True,
        unique=False,
    )

    class Meta:
        abstract = True

    def _get_fallback_text(self, field_names: tuple[str, ...]) -> str:
        """اولین فیلد غیرخالی را از بین نام‌های احتمالی در مدل پیدا و پاک‌سازی می‌کند."""
        for field_name in field_names:
            value = getattr(self, field_name, None)
            if isinstance(value, str) and value.strip():
                # حذف تگ‌های HTML (مثل <p> یا <h2> در ویرایشگرهای متن) و فاصله‌های اضافه
                clean_text = " ".join(strip_tags(value).split())
                if clean_text:
                    return clean_text
        return ""

    @property
    def effective_meta_title(self) -> str:
        if self.meta_title and self.meta_title.strip():
            return self.meta_title.strip()
        raw_title = self._get_fallback_text(("title", "name", "heading", "english_title"))
        return truncatechars(raw_title, 70)

    @property
    def effective_meta_description(self) -> str:
        if self.meta_description and self.meta_description.strip():
            return self.meta_description.strip()
        raw_desc = self._get_fallback_text(("content", "summary", "description", "short_description", "body"))
        return truncatechars(raw_desc, 160)

    def save(self, *args, **kwargs):
        updated_fields = set()
        if not self.meta_title or not self.meta_title.strip():
            self.meta_title = self.effective_meta_title
            updated_fields.add("meta_title")
        if not self.meta_description or not self.meta_description.strip():
            self.meta_description = self.effective_meta_description
            updated_fields.add("meta_description")
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | updated_fields
        super().save(*args, **kwargs)


class TimeStampMixin(models.Model):
    created_at = CreatedAtModelField()
    updated_at = models.DateTimeField(
        verbose_name=_("updated at"),
        auto_now=True,
    )

    class Meta:
        abstract = True