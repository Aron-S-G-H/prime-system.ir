from django.db import models
from django.conf import settings
from django.db.models import Q, F
from apps.product_app.models import Product
import uuid
from django.utils.translation import gettext_lazy as _
from core.fields.model_fields import PhoneNumberModelField, CreatedAtModelField


class OrderModel(models.Model):
    class PaymentStatus(models.TextChoices):
        PENDING = "pending", _("Pending payment")
        PAID = "paid", _("Paid")
        FAILED = "failed", _("Payment failed")
        CANCELLED = "cancelled", _("Cancelled")
        EXPIRED = "expired", _("Expired")

    order_uuid = models.UUIDField(
        verbose_name=_("Order reference"),
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    first_name = models.CharField(
        verbose_name=_("First name"),
        max_length=64,
    )
    last_name = models.CharField(
        verbose_name=_("Last name"),
        max_length=64,
    )
    email = models.EmailField(
        verbose_name=_("email"),
        null=True,
        blank=True,
    )
    phone = PhoneNumberModelField()
    province = models.CharField(
        verbose_name=_("Province"),
        max_length=50,
    )
    postal_code = models.CharField(
        verbose_name=_("Postal code"),
        max_length=10,
        blank=True,
    )
    address = models.TextField(
        verbose_name=_("Address"),
    )
    note = models.TextField(
        verbose_name=_("Order note"),
        blank=True,
    )
    total_amount_toman = models.PositiveBigIntegerField(
        verbose_name=_("Total amount (Toman)"),
    )
    payment_status = models.CharField(
        verbose_name=_("Payment status"),
        max_length=12,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )
    is_sms_sent = models.BooleanField(
        verbose_name=_("Confirmation SMS sent"),
        default=False,
    )
    created_at = CreatedAtModelField()

    class Meta:
        verbose_name = _("Order")
        verbose_name_plural = _("Orders")
        indexes = [
            models.Index(
                fields=["user", "-created_at"],
                name="order_user_created_idx",
            ),
        ]

    @property
    def total_amount_rial(self) -> int:
        """
        The current checkout integration assumes gateway amounts are in Rial.
        """
        return self.total_amount_toman * 10

    @property
    def is_paid(self) -> bool:
        return self.payment_status == self.PaymentStatus.PAID

    def __str__(self) -> str:
        return f"Order #{self.pk} - {self.first_name} {self.last_name}"


class OrderItemModel(models.Model):
    order = models.ForeignKey(
        OrderModel,
        verbose_name=_("Order"),
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        "product_app.Product",
        verbose_name=_("Product"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    product_id_snapshot = models.PositiveBigIntegerField(
        verbose_name=_("Product ID at purchase"),
    )

    product_name = models.CharField(
        verbose_name=_("Product name"),
        max_length=255,
    )

    product_slug = models.CharField(
        verbose_name=_("Product slug"),
        max_length=255,
        blank=True,
    )

    product_snapshot = models.JSONField(
        verbose_name=_("Product information snapshot"),
        default=dict,
        blank=True,
    )

    unit_price_toman = models.PositiveBigIntegerField(
        verbose_name=_("Unit price (Toman)"),
    )

    quantity = models.PositiveIntegerField(
        verbose_name=_("Quantity"),
    )

    line_total_toman = models.PositiveBigIntegerField(
        verbose_name=_("Line total (Toman)"),
    )

    class Meta:
        verbose_name = _("Order item")
        verbose_name_plural = _("Order items")

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="order_item_quantity_positive",
            ),
            models.CheckConstraint(
                condition=Q(
                    line_total_toman=F("unit_price_toman") * F("quantity")
                ),
                name="order_item_total_matches_quantity",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.product_name} × {self.quantity}"