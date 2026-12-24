from django.contrib.auth.models import AbstractUser
from .managers import CustomUserModelManager
from core.fields.model_fields import PhoneNumberModelField
from django.utils.translation import gettext_lazy as _


class CustomUserModel(AbstractUser):
    username = None
    email = None
    phone = PhoneNumberModelField(unique=True)

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ['first_name', 'last_name']
    objects = CustomUserModelManager()

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")

    def __str__(self) -> str:
        return self.get_full_name().strip() or self.phone