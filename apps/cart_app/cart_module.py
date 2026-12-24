from apps.product_app.models import Product

CART_SESSION_ID = 'cart'


class Cart:
    def __init__(self, request):
        self.session = request.session

        cart = self.session.get(CART_SESSION_ID)

        if not cart:
            cart = self.session[CART_SESSION_ID] = {}

        self.cart = cart

    def __iter__(self):
        cart = self.cart.copy()
        for item in cart.values():
            product = Product.objects.get(id=int(item['product_id']))
            item['product'] = product
            item['total'] = int(item['quantity']) * int(float(item['price']))
            item['unique_id'] = self.unique_id_generator(product.id, product.english_name, item['price'])
            yield item

    @staticmethod
    def unique_id_generator(product_id, product_name, product_price):
        result = f'{product_id}-{product_name}-{product_price}'
        return result

    def get_product_uniqueid(self, product):
        if product.special_price:
            return self.unique_id_generator(product.id, product.english_name, product.special_price)
        else:
            return self.unique_id_generator(product.id, product.english_name, product.base_price)

    def cart_quantity(self):
        cart = self.cart.values()
        quantity = len(cart)
        return quantity

    def total(self):
        cart = self.cart.values()
        total = sum(int(float(item['price'])) * int(item['quantity']) for item in cart)
        return total

    def add(self, product, quantity):
        unique_id = self.get_product_uniqueid(product)

        if unique_id not in self.cart:
            if product.special_price:
                self.cart[unique_id] = {
                    'quantity': 0,
                    'price': str(product.special_price),
                    'product_id': str(product.id),
                    'discount_percent': str(product.discount_percent()),
                }
            else:
                self.cart[unique_id] = {
                    'quantity': 0,
                    'price': str(product.base_price),
                    'product_id': str(product.id),
                }
        self.cart[unique_id]['quantity'] += int(quantity)
        self.save()

    def check_quantity(self, product, quantity):
        unique_id = self.get_product_uniqueid(product)
        if unique_id in self.cart:
            x = self.cart[unique_id]['quantity'] + int(quantity)
            if x > product.quantity:
                return False
            return True
        return True

    def remove_cart(self):
        del self.session[CART_SESSION_ID]

    def delete(self, unique_id):
        if unique_id in self.cart:
            del self.cart[unique_id]
            self.save()

    def save(self):
        self.session.modified = True



from django.core.exceptions import ValidationError
from django.db.models import Prefetch
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.product_app.models import Product, ProductImageModel


CART_SESSION_KEY = "cart"


def get_current_product_price(product: Product) -> int:
    """
    Return the current price from the database, never from the session.
    """
    special_price = product.special_price
    special_price_time = product.special_price_time

    if special_price is not None:
        if special_price_time is None or special_price_time > timezone.now():
            return special_price

    return product.base_price


def get_product_discount_percent(product: Product) -> int | None:
    current_price = get_current_product_price(product)

    if (
        product.base_price <= 0
        or current_price >= product.base_price
    ):
        return None

    return round(
        (product.base_price - current_price)
        * 100
        / product.base_price
    )


class Cart:
    def __init__(self, request):
        self.session = request.session
        stored_cart = self.session.get(CART_SESSION_KEY, {})
        self.cart = (stored_cart if isinstance(stored_cart, dict) else {})
        self._items = None

    def save(self):
        self.session[CART_SESSION_KEY] = self.cart
        self.session.modified = True
        self._items = None

    @property
    def items(self) -> list[dict]:
        if self._items is not None:
            return self._items

        quantities = {}

        for raw_product_id, item in self.cart.items():
            try:
                product_id = int(raw_product_id)
                quantity = int(item["quantity"])
            except (TypeError, ValueError, KeyError):
                continue

            if product_id > 0 and quantity > 0:
                quantities[product_id] = quantity

        if not quantities:
            self._items = []
            return self._items

        images_queryset = ProductImageModel.objects.only(
            "id",
            "product_id",
            "image",
        )

        products = (
            Product.objects
            .filter(pk__in=quantities)
            .prefetch_related(
                Prefetch(
                    "images",
                    queryset=images_queryset,
                )
            )
            .in_bulk()
        )

        # Remove products that no longer exist.
        valid_quantities = {}
        cart_items = []

        for product_id, quantity in quantities.items():
            product = products.get(product_id)

            if product is None:
                continue

            valid_quantities[str(product_id)] = {
                "quantity": quantity,
            }

            unit_price = get_current_product_price(product)

            images = list(product.images.all())

            cart_items.append(
                {
                    "product": product,
                    "product_id": product.pk,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "total": unit_price * quantity,
                    "discount_percent": get_product_discount_percent(
                        product
                    ),
                    "image": images[0] if images else None,
                    "is_available": (
                        product.availability
                        and not product.disable_order
                        and product.quantity >= quantity
                    ),
                    "available_quantity": product.quantity,
                }
            )

        if valid_quantities != self.cart:
            self.cart = valid_quantities
            self.save()

        self._items = cart_items

        return self._items

    def __iter__(self):
        return iter(self.items)

    def __len__(self):
        return len(self.items)

    @property
    def total(self) -> int:
        return sum(item["total"] for item in self.items)

    @property
    def cart_quantity(self) -> int:
        """
        Total number of product units, not number of cart lines.
        Does not require a database query.
        """
        total = 0

        for item in self.cart.values():
            try:
                total += max(0, int(item.get("quantity", 0)))
            except (TypeError, ValueError):
                continue

        return total

    @property
    def line_count(self) -> int:
        return len(self.cart)

    def get_quantities(self) -> dict[int, int]:
        result = {}

        for product_id, item in self.cart.items():
            try:
                result[int(product_id)] = int(item["quantity"])
            except (TypeError, ValueError, KeyError):
                continue

        return result

    @staticmethod
    def validate_product(product, quantity):
        if quantity < 1:
            raise ValidationError(
                _("Quantity must be at least one."),
                code="invalid_quantity",
            )

        if not product.availability or product.disable_order:
            raise ValidationError(
                _("This product is currently unavailable."),
                code="product_unavailable",
            )

        if product.quantity < quantity:
            raise ValidationError(
                _("The requested quantity exceeds available stock."),
                code="insufficient_stock",
            )

    def add(self, product, quantity=1):
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            raise ValidationError(_("Enter a valid quantity."), code="invalid_quantity",)
        product_id = str(product.pk)
        existing_quantity = self.cart.get(
            product_id,
            {},
        ).get("quantity", 0)

        self.validate_product(
            product,
            int(existing_quantity) + quantity,
        )

        self.cart[product_id] = {
            "quantity": int(existing_quantity) + quantity,
        }

        self.save()

    def update_quantities(self, quantities: dict):
        if not isinstance(quantities, dict):
            raise ValidationError(_("Invalid cart data."))

        current_quantities = self.get_quantities()

        normalized = {}

        for raw_product_id, raw_quantity in quantities.items():
            try:
                product_id = int(raw_product_id)
                quantity = int(raw_quantity)
            except (TypeError, ValueError):
                raise ValidationError(
                    _("Invalid product or quantity.")
                )

            if product_id not in current_quantities:
                raise ValidationError(
                    _("The product is not in your cart.")
                )

            normalized[product_id] = quantity

        products = Product.objects.in_bulk(normalized.keys())

        # Validate all rows before modifying the session.
        for product_id, quantity in normalized.items():
            product = products.get(product_id)

            if product is None:
                raise ValidationError(
                    _("A product in your cart no longer exists.")
                )

            self.validate_product(product, quantity)

        updated_cart = self.cart.copy()

        for product_id, quantity in normalized.items():
            updated_cart[str(product_id)] = {
                "quantity": quantity,
            }

        self.cart = updated_cart
        self.save()

    def delete(self, product_id):
        self.cart.pop(str(product_id), None)
        self.save()

    def clear(self):
        self.cart = {}
        self.session.pop(CART_SESSION_KEY, None)
        self.session.modified = True
        self._items = []