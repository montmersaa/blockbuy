from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),
    path('category/<slug:slug>/', views.category_products, name='category_products'),
    path('seller/products/', views.seller_product_list, name='seller_product_list'),
    path('seller/products/create/', views.seller_product_create, name='seller_product_create'),
    path('seller/products/<int:pk>/edit/', views.seller_product_edit, name='seller_product_edit'),
    path('seller/products/<int:pk>/delete/', views.seller_product_delete, name='seller_product_delete'),
]
