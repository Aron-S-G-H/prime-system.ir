from utils.encrypt_data import encrypt_data
from django.core.cache import cache
import json
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.generic import TemplateView
from apps.product_app.models import Product
from .cart_module import Cart
from .forms import CheckoutForm
from .services import create_pending_order


class CartDetailView(TemplateView):
    template_name = 'cart_app/cart.html'


class CartAddView(View):
    http_method_names = ["post"]

    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id)
        cart = Cart(request)
        try:
            quantity = request.POST.get("quantity", "1")
            cart.add(product, quantity)
        except ValidationError as error:
            return JsonResponse({"message": error.messages[0]}, status=400)
        return JsonResponse({"message": _("Product added to cart."), "cart_quantity": cart.cart_quantity}, status=201)


class CartRemoveView(View):
    http_method_names = ["post"]

    def post(self, request, product_id):
        cart = Cart(request)
        cart.delete(product_id)
        return JsonResponse({"message": _("Product removed from cart."), "cart_quantity": cart.cart_quantity},status=200)


class CartUpdateView(View):
    http_method_names = ["post"]

    def post(self, request):
        raw_data = request.POST.get("data", "")
        try:
            quantities = json.loads(raw_data)
        except (TypeError, ValueError):
            return JsonResponse({"message": _("Invalid cart data.")}, status=400)
        cart = Cart(request)
        try:
            cart.update_quantities(quantities)
        except ValidationError as error:
            return JsonResponse({"message": error.messages[0]}, status=400)
        return JsonResponse({"message": _("Cart updated successfully."), "total": cart.total, "cart_quantity": cart.cart_quantity}, status=200)


class CheckoutView(View):
    def get(self, request):
        cart = Cart(request)
        if not cart.cart_quantity:
            return redirect("cart:detail")
        form = CheckoutForm(
            initial={
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "phone": request.user.phone,
            }
        )
        return render(request, "cart_app/checkout.html", {"form": form})

    def post(self, request):
        cart = Cart(request)
        if not cart.cart_quantity:
            return redirect("cart:detail")
        form = CheckoutForm(request.POST)
        if not form.is_valid():
            return render(request, "cart_app/checkout.html", {"form": form}, status=400)
        try:
            order = create_pending_order(
                user=request.user,
                checkout_data=form.cleaned_data,
                cart=cart,
            )
        except ValidationError as error:
            form.add_error(None, error)
            return render(request, "cart_app/checkout.html", {"form": form}, status=400)

        order_uuid = str(order.order_uuid)
        order_id = order.id
        cache.set(order_uuid, order_id, timeout=600)
        amount = f'{cart.total}0'
        data = {'amount': amount, 'order_id': order_id}
        context = {
            'order_uuid': order_uuid,
            'data': encrypt_data(data),
        }
        cart.clear()
        return render(request, 'cart_app/redirect_to_payment.html', context)