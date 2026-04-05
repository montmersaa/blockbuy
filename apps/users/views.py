from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import User, SellerProfile


def register_customer(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name  = request.POST.get('last_name', '').strip()
        username   = request.POST.get('username', '').strip()
        email      = request.POST.get('email', '').strip()
        password1  = request.POST.get('password1', '')
        password2  = request.POST.get('password2', '')
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
        elif not username:
            messages.error(request, 'Username is required.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        elif email and User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        else:
            user = User.objects.create_user(
                username=username, email=email, password=password1,
                first_name=first_name, last_name=last_name, role='customer'
            )
            login(request, user)
            messages.success(request, f'Welcome to BlockBuy, {first_name or username}!')
            return redirect('home')
    return render(request, 'users/register_customer.html', {})


def register_seller(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name  = request.POST.get('last_name', '').strip()
        username   = request.POST.get('username', '').strip()
        email      = request.POST.get('email', '').strip()
        store_name = request.POST.get('store_name', '').strip()
        password1  = request.POST.get('password1', '')
        password2  = request.POST.get('password2', '')
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
        elif not username:
            messages.error(request, 'Username is required.')
        elif not store_name:
            messages.error(request, 'Store name is required.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        elif email and User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        else:
            user = User.objects.create_user(
                username=username, email=email, password=password1,
                first_name=first_name, last_name=last_name, role='seller'
            )
            SellerProfile.objects.create(user=user, store_name=store_name)
            login(request, user)
            messages.success(request, f'Welcome {first_name or username}! Your store is ready.')
            return redirect('seller_dashboard')
    return render(request, 'users/register_seller.html', {})


def user_login(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)
    if request.method == 'POST':
        username_or_email = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # Try authenticating with username first
        user = authenticate(request, username=username_or_email, password=password)

        # If that fails, try finding user by email
        if user is None:
            try:
                u = User.objects.get(email=username_or_email)
                user = authenticate(request, username=u.username, password=password)
            except User.DoesNotExist:
                pass

        if user:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return _redirect_by_role(user)
        else:
            messages.error(request, 'Invalid username/email or password.')

    return render(request, 'users/login.html', {})


def _redirect_by_role(user):
    if user.role == 'seller':
        return redirect('seller_dashboard')
    elif user.is_staff:
        return redirect('admin:index')
    return redirect('home')


def user_logout(request):
    logout(request)
    return redirect('home')


@login_required
def profile(request):
    if request.method == 'POST':
        request.user.first_name   = request.POST.get('first_name', request.user.first_name)
        request.user.last_name    = request.POST.get('last_name', request.user.last_name)
        request.user.email        = request.POST.get('email', request.user.email)
        request.user.phone_number = request.POST.get('phone_number', request.user.phone_number)
        request.user.save()
        messages.success(request, 'Profile updated.')
        return redirect('profile')
    return render(request, 'users/profile.html', {})


@login_required
def seller_dashboard(request):
    if request.user.role != 'seller':
        messages.error(request, 'Seller account required.')
        return redirect('home')
    from products.models import Product
    from orders.models import OrderItem
    products = Product.objects.filter(seller=request.user)
    order_items = OrderItem.objects.filter(
        product__seller=request.user
    ).select_related('order', 'product').order_by('-order__created_at')
    total_revenue = sum(item.subtotal for item in order_items if item.order.payment_status == 'paid')
    return render(request, 'users/seller_dashboard.html', {
        'products': products,
        'recent_orders': order_items[:5],
        'total_products': products.count(),
        'total_orders': order_items.count(),
        'total_revenue': total_revenue,
        'pending_orders': order_items.filter(order__status='pending').count(),
    })
