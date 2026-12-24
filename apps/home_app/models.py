from django.core.validators import RegexValidator
from django.db import models
from core.fields.model_fields import EditorModelField
from core.fields.model_fields import PhoneNumberModelField, ImageModelField, FileModelField
from django.utils.translation import gettext_lazy as _

class AbstractBannerModel(models.Model):
    url = models.URLField(
        blank=True,
        verbose_name=_('url'),
        help_text=_('target page URL'),
    )
    is_visible = models.BooleanField(
        default=True,
        db_default=True,
        verbose_name=_('visibility'),
        help_text=_('is banner visible'),
    )

    class Meta:
        abstract = True

class SliderBannerModel(AbstractBannerModel):
    image = ImageModelField(
        upload_to='slider_banners',
        verbose_name=_('desktop banner'),
        help_text=_('desktop banner resolution 2048 × 427 px'),
    )
    phone_image = ImageModelField(
        upload_to='slider_banners/phone',
        verbose_name=_('phone banner'),
        help_text=_('phone banner resolution 1780 × 890 px'),
    )

    def __str__(self):
        return self.image.name

    class Meta:
        verbose_name = _("slider banner")
        verbose_name_plural = _("slider banners")


class SquareBannerModel(AbstractBannerModel):
    image = ImageModelField(
        upload_to='square_banners',
        verbose_name=_('square banner'),
        help_text=_('banner resolution 1080 × 1080 px'),
    )

    def __str__(self):
        return self.image.name

    class Meta:
        verbose_name = _("square banner")
        verbose_name_plural = _("square banners")


class RectangleBannerModel(AbstractBannerModel):
    image = ImageModelField(
        upload_to='rectangle_banners',
        verbose_name=_('rectangle banner'),
        help_text=_('banner resolution 820 × 328 px'),
    )

    def __str__(self):
        return self.image.name

    class Meta:
        verbose_name = _("rectangle banner")
        verbose_name_plural = _("rectangle banners")


class SiteSettingModel(models.Model):
    logo = ImageModelField(
        upload_to='site_logo',
        verbose_name=_('site logo'),
        help_text=_('logo resolution 1000 × 300 px'),
    )
    address = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_('address'),
        help_text=_('150 characters'),
    )
    email = models.EmailField(
        blank=True,
        verbose_name=_('email'),
    )
    call_center = models.CharField(
        max_length=8,
        blank=True,
        validators=[RegexValidator(
            regex=r'^\d{8}$',
            message=_('call center number must be exactly 8 digits'),
            code='invalid_call_center',
        )],
        verbose_name=_('call center'),
        help_text=_('8 digits'),
    )
    phone_number = PhoneNumberModelField(blank=True)
    second_phone_number = PhoneNumberModelField(
        blank=True,
        verbose_name=_('second phone number'),
    )
    whatsapp_number = PhoneNumberModelField(
        blank=True,
        verbose_name=_('whatsapp number'),
    )
    instagram_id = models.CharField(
        max_length=24,
        blank=True,
        verbose_name=_('instagram id'),
        help_text=_('24 characters'),
    )
    about_us_title= models.CharField(
        max_length=48,
        verbose_name=_('about us title'),
        help_text=_('48 characters'),
    )
    about_us_content = EditorModelField()

    def save(self, *args, **kwargs):
        self.pk = 1 # always save on instance 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

    class Meta:
        verbose_name = _("site setting")
        verbose_name_plural = _("site settings")


class CompanyLogoModel(models.Model):
    company_name = models.CharField(
        max_length=24,
        validators=[RegexValidator(
            regex=r'^[a-zA-Z]+(?:\s[a-zA-Z]+)*$',
            message=_('company name must contain only english letters'),
            code='invalid_company_name',
        )],
        verbose_name=_('company name'),
        help_text=_('24 characters')
    )
    image = ImageModelField(
        upload_to='company_logos',
        verbose_name=_('compony logo'),
        help_text=_('logo resolution 600 × 284 px'),
    )

    def __str__(self):
        return self.company_name

    class Meta:
        verbose_name = _("compony logo")
        verbose_name_plural = _("compony logos")
        ordering = ['company_name']


class FileUploadModel(models.Model):
    file = FileModelField()

    def __str__(self):
        return self.file.name

    class Meta:
        verbose_name = _("upload file")
        verbose_name_plural = _("uploaded files")