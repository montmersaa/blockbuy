from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, SellerProfile


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    fieldsets = UserAdmin.fieldsets + (
        ('BlockBuy Info', {'fields': ('role', 'phone_number', 'address', 'profile_picture')}),
    )


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ('store_name', 'user', 'is_verified', 'total_sales', 'created_at')
    list_filter = ('is_verified',)
    search_fields = ('store_name', 'user__username')