from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('register/', views.register_customer, name='register_customer'),
    path('register/seller/', views.register_seller, name='register_seller'),
    path('profile/', views.profile, name='profile'),
    path('dashboard/', views.seller_dashboard, name='seller_dashboard'),
]
