from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch, F
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.product_app.models import (
    Product,
    ProductAttributeValue,
)

from .cart_module import get_current_product_price
from .models import OrderModel, OrderItemModel


ORDER_PAYMENT_TIMEOUT = timedelta(minutes=15)


@transaction.atomic
def create_pending_order(*, user, checkout_data, cart):

    quantities = cart.get_quantities()

    if not quantities:
        raise ValidationError(
            _("Your cart is empty.")
        )

    attribute_queryset = (
        ProductAttributeValue.objects
        .select_related("attribute")
    )

    products = list(
        Product.objects
        .select_for_update()
        .filter(pk__in=quantities.keys())
        .prefetch_related(
            Prefetch(
                "attributes",
                queryset=attribute_queryset,
            )
        )
        .order_by("pk")
    )

    products_by_id = {
        product.pk: product
        for product in products
    }

    if len(products_by_id) != len(quantities):
        raise ValidationError(
            _("One or more products in your cart no longer exist.")
        )

    order_items = []
    total_amount = 0

    for product_id, quantity in quantities.items():

        product = products_by_id[product_id]

        if not product.availability or product.disable_order:
            raise ValidationError(
                _("%(product)s is currently unavailable.")
                % {"product": product.name}
            )

        if quantity < 1 or quantity > product.quantity:
            raise ValidationError(
                _("The available quantity for %(product)s has changed.")
                % {"product": product.name}
            )

        unit_price = get_current_product_price(product)
        line_total = unit_price * quantity

        attributes_snapshot = [
            {
                "name": attribute.attribute.name,
                "value": attribute.value,
            }
            for attribute in product.attributes.all()
        ]

        product_snapshot = {
            "name": product.name,
            "english_name": product.english_name,
            "slug": product.slug,
            "attributes": attributes_snapshot,
        }

        order_items.append(
            {
                "product": product,
                "product_id_snapshot": product.pk,
                "product_name": product.name,
                "product_slug": product.slug,
                "product_snapshot": product_snapshot,
                "unit_price_toman": unit_price,
                "quantity": quantity,
                "line_total_toman": line_total,
            }
        )

        total_amount += line_total

    if total_amount <= 0:
        raise ValidationError(
            _("The order total is invalid.")
        )

    now = timezone.now()

    order = OrderModel.objects.create(
        user=user,
        first_name=checkout_data["first_name"],
        last_name=checkout_data["last_name"],
        email=checkout_data.get("email") or None,
        phone=checkout_data["phone"],
        state=checkout_data["state"],
        postal_code=checkout_data.get("postal_code") or "",
        address=checkout_data["address"],
        note=checkout_data.get("note") or "",
        total_amount_toman=total_amount,
        payment_status=OrderModel.PaymentStatus.PENDING,
        stock_reserved=True,
        expires_at=now + ORDER_PAYMENT_TIMEOUT,
    )

    OrderItemModel.objects.bulk_create(
        [
            OrderItemModel(
                order=order,
                **item,
            )
            for item in order_items
        ]
    )

    # Reserve inventory while the product rows are locked.
    for item in order_items:
        product = item["product"]
        product.quantity -= item["quantity"]
        product.save(update_fields=["quantity"])

    return order


@transaction.atomic
def release_order_stock(
    order_id: int,
    final_status: str,
) -> bool:

    order = (
        OrderModel.objects
        .select_for_update()
        .filter(pk=order_id)
        .first()
    )

    if order is None:
        return False

    if order.payment_status != OrderModel.PaymentStatus.PENDING:
        return False

    if not order.stock_reserved:
        return False

    items = list(
        order.items.values_list(
            "product_id_snapshot",
            "quantity",
        )
    )

    for product_id, quantity in items:
        Product.objects.filter(
            pk=product_id,
        ).update(
            quantity=F("quantity") + quantity,
        )

    order.stock_reserved = False
    order.payment_status = final_status

    order.save(
        update_fields=[
            "stock_reserved",
            "payment_status",
        ]
    )

    return True


@transaction.atomic
def mark_order_as_paid(
    *,
    order_uuid,
    payment_reference: str,
) -> OrderModel:

    order = (
        OrderModel.objects
        .select_for_update()
        .get(order_uuid=order_uuid)
    )

    # Make the operation idempotent.
    if order.payment_status == OrderModel.PaymentStatus.PAID:
        return order

    if order.payment_status != OrderModel.PaymentStatus.PENDING:
        raise ValidationError(
            _("This order is no longer awaiting payment.")
        )

    if not order.stock_reserved:
        raise ValidationError(
            _("The inventory reservation for this order is no longer valid.")
        )

    order.payment_status = OrderModel.PaymentStatus.PAID
    order.stock_reserved = False
    order.payment_reference = payment_reference
    order.paid_at = timezone.now()

    order.save(
        update_fields=[
            "payment_status",
            "stock_reserved",
            "payment_reference",
            "paid_at",
        ]
    )

    return order