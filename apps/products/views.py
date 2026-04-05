from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import Product, Category, ProductReview


def home(request):
    featured_products = Product.objects.filter(is_available=True, is_featured=True)[:8]
    latest_products = Product.objects.filter(is_available=True).order_by('-created_at')[:8]
    categories = Category.objects.all()
    return render(request, 'products/home.html', {
        'featured_products': featured_products,
        'latest_products': latest_products,
        'categories': categories,
    })


def product_list(request):
    products = Product.objects.filter(is_available=True).select_related('category', 'seller')
    categories = Category.objects.all()

    q = request.GET.get('q')
    category_slug = request.GET.get('category')
    sort = request.GET.get('sort', 'newest')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')

    active_category = None
    if q:
        products = products.filter(name__icontains=q) | products.filter(description__icontains=q)
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            products = products.filter(category=active_category)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    else:
        products = products.order_by('-created_at')

    paginator = Paginator(products, 12)
    products = paginator.get_page(request.GET.get('page'))

    return render(request, 'products/product_list.html', {
        'products': products,
        'categories': categories,
        'active_category': active_category,
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_available=True)
    reviews = product.reviews.select_related('user').all()
    related_products = Product.objects.filter(
        category=product.category, is_available=True
    ).exclude(id=product.id)[:4]

    user_reviewed = False
    if request.user.is_authenticated:
        user_reviewed = reviews.filter(user=request.user).exists()
        if request.method == 'POST' and not user_reviewed:
            rating = int(request.POST.get('rating', 5))
            comment = request.POST.get('comment', '').strip()
            if comment:
                ProductReview.objects.create(
                    product=product, user=request.user,
                    rating=rating, comment=comment
                )
                messages.success(request, 'Review submitted!')
                return redirect('product_detail', slug=slug)

    return render(request, 'products/product_detail.html', {
        'product': product,
        'reviews': reviews,
        'related_products': related_products,
        'user_reviewed': user_reviewed,
        'avg_rating': product.avg_rating,
    })


def category_products(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(category=category, is_available=True)
    paginator = Paginator(products, 12)
    products = paginator.get_page(request.GET.get('page'))
    categories = Category.objects.all()
    return render(request, 'products/category_products.html', {
        'category': category,
        'products': products,
        'categories': categories,
    })


@login_required
def seller_product_list(request):
    products = Product.objects.filter(seller=request.user)
    return render(request, 'users/seller_dashboard.html', {'products': products})


@login_required
def seller_product_create(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        price = request.POST.get('price')
        original_price = request.POST.get('original_price') or None
        stock = request.POST.get('stock', 0)
        category_id = request.POST.get('category') or None
        is_featured = 'is_featured' in request.POST
        image = request.FILES.get('image')

        if not name or not description or not price:
            messages.error(request, 'Name, description and price are required.')
        else:
            product = Product.objects.create(
                seller=request.user,
                name=name,
                description=description,
                price=price,
                original_price=original_price,
                stock=stock,
                category_id=category_id,
                is_featured=is_featured,
            )
            if image:
                product.image = image
                product.save()
            messages.success(request, f'"{name}" listed successfully!')
            return redirect('seller_dashboard')

    # Pass a dummy form-like object for template compatibility
    class FakeForm:
        instance = type('obj', (object,), {
            'pk': None, 'name': '', 'description': '', 'price': '',
            'original_price': '', 'stock': '', 'category_id': None,
            'is_featured': False, 'image': None
        })()
    return render(request, 'products/seller_product_form.html', {
        'form': FakeForm(),
        'categories': categories,
    })


@login_required
def seller_product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    categories = Category.objects.all()
    if request.method == 'POST':
        product.name = request.POST.get('name', product.name).strip()
        product.description = request.POST.get('description', product.description).strip()
        product.price = request.POST.get('price', product.price)
        product.original_price = request.POST.get('original_price') or None
        product.stock = request.POST.get('stock', product.stock)
        product.category_id = request.POST.get('category') or None
        product.is_featured = 'is_featured' in request.POST
        if request.FILES.get('image'):
            product.image = request.FILES['image']
        product.save()
        messages.success(request, 'Product updated!')
        return redirect('seller_dashboard')

    class FakeForm:
        instance = product
    return render(request, 'products/seller_product_form.html', {
        'form': FakeForm(),
        'categories': categories,
    })


@login_required
def seller_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted.')
        return redirect('seller_dashboard')
    return render(request, 'products/seller_product_delete.html', {'product': product})
