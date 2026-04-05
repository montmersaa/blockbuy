from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Order, OrderItem, OrderTracking
from cart.models import Cart
from decimal import Decimal


@login_required
def checkout(request):
    try:
        cart = Cart.objects.get(user=request.user)
    except Cart.DoesNotExist:
        messages.warning(request, 'Your cart is empty.')
        return redirect('cart_detail')

    items = cart.items.select_related('product').all()
    if not items:
        messages.warning(request, 'Your cart is empty.')
        return redirect('cart_detail')

    if request.method == 'POST':
        order = Order.objects.create(
            user=request.user,
            shipping_name=request.POST.get('shipping_name', ''),
            shipping_email=request.POST.get('shipping_email', request.user.email),
            shipping_phone=request.POST.get('shipping_phone', ''),
            shipping_address=request.POST.get('shipping_address', ''),
            shipping_city=request.POST.get('shipping_city', ''),
            shipping_country=request.POST.get('shipping_country', 'Kenya'),
            payment_method=request.POST.get('payment_method', 'mpesa'),
            total_amount=cart.total,
        )
        for item in items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                product_name=item.product.name,
                product_price=item.product.price,
                quantity=item.quantity,
            )
        OrderTracking.objects.create(order=order, status='Order Placed', description='Your order has been received.')
        cart.items.all().delete()
        return redirect('payment_initiate', order_id=order.id)

    return render(request, 'orders/checkout.html', {'cart': cart, 'items': items})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'orders/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    tracking = order.tracking.all()
    return render(request, 'orders/order_detail.html', {'order': order, 'tracking': tracking})


@login_required
def seller_orders(request):
    from products.models import Product
    seller_products = Product.objects.filter(seller=request.user)
    order_items = OrderItem.objects.filter(
        product__in=seller_products
    ).select_related('order', 'product').order_by('-order__created_at')
    return render(request, 'orders/seller_orders.html', {'order_items': order_items})


@login_required
def seller_update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        order.status = request.POST.get('status', order.status)
        order.save()
        OrderTracking.objects.create(
            order=order,
            status=order.get_status_display(),
            description='Status updated by seller.'
        )
        messages.success(request, 'Order status updated.')
    return redirect('seller_orders')
