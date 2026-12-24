from django.contrib.auth.base_user import BaseUserManager
from core.validators import normalize_digits
from django.utils.translation import gettext_lazy as _


class CustomUserModelManager(BaseUserManager):
    def _create_user(self, phone: str, password: str | None, **extra_fields):
        if not phone:
            raise ValueError(_("phone number required"))
        phone = normalize_digits(phone)
        user = self.model(phone=phone, **extra_fields)
        if password is None:
            user.set_unusable_password()
        else:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, phone: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(phone=phone, password=password, **extra_fields)

    def create_superuser(self, phone: str, password: str | None = None, **extra_fields):
        if not password:
            raise ValueError(_("password required"))
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if not extra_fields.get("is_staff"):
            raise ValueError(_("superusers must have is_staff=True"))
        if not extra_fields.get("is_superuser"):
            raise ValueError(_("superusers must have is_superuser=True"))
        return self._create_user(phone=phone, password=password, **extra_fields)