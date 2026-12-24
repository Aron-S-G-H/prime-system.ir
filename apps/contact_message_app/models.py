from django.db import models
from django.conf import settings
from core.fields.model_fields import CreatedAtModelField
from django.utils.translation import gettext_lazy as _


class ContactMessageModel(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_messages",
        verbose_name=_("Sender"),
    )
    message = models.TextField(
        max_length=1000,
        verbose_name=_("message"),
    )
    created_at = CreatedAtModelField()
    is_read = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name=_("Is read"),
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Read at"),
    )

    class Meta:
        verbose_name = _("Contact message")
        verbose_name_plural = _("Contact messages")

    def __str__(self):
        return f"Contact message #{self.pk}"