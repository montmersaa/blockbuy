"""
Authentication service - separated business logic for auth operations
"""
from django.contrib.auth import authenticate, login, logout
from apps.users.models import User, SellerProfile


class AuthService:
    @staticmethod
    def register_customer(username, email, password, first_name='', last_name='', phone=''):
        if User.objects.filter(username=username).exists():
            raise ValueError('Username already taken.')
        if User.objects.filter(email=email).exists():
            raise ValueError('Email already registered.')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone,
            role='customer',
        )
        return user

    @staticmethod
    def register_seller(username, email, password, store_name, first_name='', last_name='', phone=''):
        if User.objects.filter(username=username).exists():
            raise ValueError('Username already taken.')
        if User.objects.filter(email=email).exists():
            raise ValueError('Email already registered.')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone,
            role='seller',
        )
        SellerProfile.objects.create(user=user, store_name=store_name)
        return user

    @staticmethod
    def authenticate_user(request, username, password):
        user = authenticate(request, username=username, password=password)
        if user and user.is_active:
            login(request, user)
            return user
        return None

    @staticmethod
    def get_redirect_url(user):
        if user.is_seller():
            return '/users/dashboard/'
        elif user.is_admin_user():
            return '/admin/'
        return '/'