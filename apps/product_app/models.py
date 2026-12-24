from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from core.mixins import TimeStampMixin, SeoMixin
from colorfield.fields import ColorField
from django.utils.text import slugify
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from core.fields.model_fields import EditorModelField
from core.fields.model_fields import TitleModelField, SlugModelField, ImageModelField, CreatedAtModelField


class BaseCategoryModel(models.Model):
    title = TitleModelField(max_length=50)
    english_title = TitleModelField(max_length=50, verbose_name=_("english title"))
    slug = SlugModelField(max_length=64)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.english_title)
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = (set(kwargs["update_fields"]) | {"slug"})
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class GeneralCategoryModel(BaseCategoryModel):
    title = TitleModelField(max_length=30)
    english_title = TitleModelField(max_length=30, verbose_name=_("english title"))
    image = ImageModelField(
        upload_to='general_categories',
        verbose_name=_('image'),
        blank=True,
    )

    class Meta:
        verbose_name = _("General category")
        verbose_name_plural = _("General categories")


class CategoryModel(BaseCategoryModel):
    general_category = models.ForeignKey(
        GeneralCategoryModel,
        related_name='subs',
        on_delete=models.PROTECT,
        verbose_name=_("General category"),
    )
    parent_category = models.ForeignKey(
        'self',
        related_name='subs',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name=_("Parent category"),
    )
    icon = ImageModelField(
        upload_to='categories',
        blank=True,
        verbose_name=_('icon'),
        help_text=_("icon size 64 × 64 pixels"),
    )

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")

    def clean(self) -> None:
        super().clean()
        if not self.parent_category_id:
            return
        if self.pk == self.parent_category_id:
            raise ValidationError({"parent_category": _("A category cannot be its own parent")})
        if self.parent_category.general_category_id != self.general_category_id:
            raise ValidationError({"parent_category": _("Parent and child categories must belong to the same group")})
        if self.parent_category.parent_category_id:
            raise ValidationError({"parent_category": _("Only one level of subcategories is supported")})


class ColorModel(models.Model):
    title = TitleModelField(max_length=50)
    hex_color = ColorField(
        default='#FF0000',
        unique=True,
        verbose_name=_("hex color"),
    )

    class Meta:
        verbose_name = _("Color")
        verbose_name_plural = _("Colors")


class Product(TimeStampMixin, SeoMixin):
    category = models.ForeignKey(
        CategoryModel,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name=_("category"),
    )
    title = TitleModelField(
        max_length=254,
        db_index=True,
        unique=False,
    )
    english_name = TitleModelField(
        max_length=254,
        verbose_name=_("english title"),
        unique=False,
    )
    description = EditorModelField()
    specification = models.JSONField(null=True, blank=True)
    base_price = models.PositiveIntegerField()
    color = models.ManyToManyField(ColorModel, blank=True, related_name='products')
    special_price = models.PositiveIntegerField(null=True, blank=True)
    special_price_time = models.DateTimeField(null=True, blank=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    availability = models.BooleanField(default=True)
    disable_order = models.BooleanField(default=False)
    second_hand = models.BooleanField(default=False)
    slug = SlugModelField(max_length=256)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = _("Product")
        verbose_name_plural = _("Products")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(base_price__gt=0),
                name="product_base_price_gt_zero",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(special_price__isnull=True) | (models.Q(special_price__gt=0) & models.Q(special_price__lt=models.F("base_price")))
                ),
                name="product_special_price_valid",
            ),
        ]

    def get_absolute_url(self):
        return reverse('product:detail', kwargs={'slug': self.slug})

    def discount_percent(self):
        if not self.has_active_special_price:
            return None
        return round((self.base_price - self.special_price) * 100 / self.base_price)

    @property
    def has_active_special_price(self):
        if (self.special_price is None
            or self.base_price <= 0
            or self.special_price <= 0
            or self.special_price >= self.base_price
        ):
            return False
        return self.special_price_time is None or self.special_price_time > timezone.now()

    @property
    def current_price(self):
        if self.has_active_special_price:
            return self.special_price
        return self.base_price

    @property
    def can_be_purchased(self):
        return self.availability and not self.disable_order and self.quantity > 0

    def average_rating(self):
        comments = self.comments.filter(rating__gt=0)
        if comments.exists():
            rating_avg = comments.aggregate(models.Avg('rating'))['rating__avg']
            return round(rating_avg, 1)
        return 0.0

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.english_title)
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = (set(kwargs["update_fields"]) | {"slug"})
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ProductImageModel(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name=_("Product")
    )
    image = ImageModelField(
        upload_to='product_images',
        verbose_name=_('image'),
        help_text=_("image resolution 800 × 800 pixels"),
    )

    class Meta:
        verbose_name = _("Product image")
        verbose_name_plural = _("Product images")


class ProductAttribute(models.Model):
    name = models.CharField(max_length=255)

    class Meta:
        verbose_name = _("Product attribute")
        verbose_name_plural = _("Product attributes")

    def __str__(self):
        return self.name


class ProductAttributeValue(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='attributes')
    attribute = models.ForeignKey(ProductAttribute, on_delete=models.CASCADE)
    value = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.attribute.name}: {self.value}"


class ProductComment(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name=_("Product"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='product_comments',
        verbose_name=_("user"),
        null=True,
        blank=True,
    )
    comment = models.TextField(
        verbose_name=_("comment"),
    )
    pros_cons = models.JSONField(
        default=dict,
        blank=True,
    )
    rating = models.PositiveSmallIntegerField(
        verbose_name=_("rating"),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    created_at = CreatedAtModelField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(rating__gte=0) & Q(rating__lte=5)),
                name="product_comment_rating_0_5",
            ),
        ]

    def __str__(self) -> str:
        author = self.user or _("Deleted user")
        return f"{author} - {self.comment[:40]}"
