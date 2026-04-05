# BlockBuy Fix Script - Run this from C:\Users\Mersa\blockbuy\
# Open PowerShell, cd to your project, then run: .\fix_blockbuy.ps1

Write-Host "Fixing BlockBuy app configuration..." -ForegroundColor Cyan

# ── Fix manage.py ──
Set-Content -Path "manage.py" -Value @'
#!/usr/bin/env python
"""Django command-line utility for administrative tasks."""
import os
import sys
from pathlib import Path


def main():
    BASE_DIR = Path(__file__).resolve().parent
    sys.path.insert(0, str(BASE_DIR / 'apps'))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'blockbuy.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError("Couldn't import Django.") from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
'@
Write-Host "  [OK] manage.py" -ForegroundColor Green

# ── Fix apps/users/apps.py ──
Set-Content -Path "apps\users\apps.py" -Value @'
from django.apps import AppConfig

class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'users'
    label = 'users'
'@
Write-Host "  [OK] apps/users/apps.py" -ForegroundColor Green

# ── Fix apps/products/apps.py ──
Set-Content -Path "apps\products\apps.py" -Value @'
from django.apps import AppConfig

class ProductsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'products'
    label = 'products'
'@
Write-Host "  [OK] apps/products/apps.py" -ForegroundColor Green

# ── Fix apps/cart/apps.py ──
Set-Content -Path "apps\cart\apps.py" -Value @'
from django.apps import AppConfig

class CartConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cart'
    label = 'cart'
'@
Write-Host "  [OK] apps/cart/apps.py" -ForegroundColor Green

# ── Fix apps/orders/apps.py ──
Set-Content -Path "apps\orders\apps.py" -Value @'
from django.apps import AppConfig

class OrdersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'orders'
    label = 'orders'
'@
Write-Host "  [OK] apps/orders/apps.py" -ForegroundColor Green

# ── Fix apps/payments/apps.py ──
Set-Content -Path "apps\payments\apps.py" -Value @'
from django.apps import AppConfig

class PaymentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'payments'
    label = 'payments'
'@
Write-Host "  [OK] apps/payments/apps.py" -ForegroundColor Green

# ── Fix all __init__.py files ──
Set-Content -Path "apps\users\__init__.py"    -Value "default_app_config = 'users.apps.UsersConfig'"
Set-Content -Path "apps\products\__init__.py" -Value "default_app_config = 'products.apps.ProductsConfig'"
Set-Content -Path "apps\cart\__init__.py"     -Value "default_app_config = 'cart.apps.CartConfig'"
Set-Content -Path "apps\orders\__init__.py"   -Value "default_app_config = 'orders.apps.OrdersConfig'"
Set-Content -Path "apps\payments\__init__.py" -Value "default_app_config = 'payments.apps.PaymentsConfig'"
Write-Host "  [OK] All __init__.py files" -ForegroundColor Green

# ── Verify ──
Write-Host ""
Write-Host "Verifying fix..." -ForegroundColor Cyan
$content = Get-Content "apps\users\apps.py" -Raw
if ($content -match "name = 'users'") {
    Write-Host "  [VERIFIED] apps/users/apps.py has correct name" -ForegroundColor Green
} else {
    Write-Host "  [FAILED] apps/users/apps.py still has wrong name!" -ForegroundColor Red
}

$content = Get-Content "manage.py" -Raw
if ($content -match "sys.path.insert") {
    Write-Host "  [VERIFIED] manage.py has sys.path fix" -ForegroundColor Green
} else {
    Write-Host "  [FAILED] manage.py missing sys.path fix!" -ForegroundColor Red
}

Write-Host ""
Write-Host "Done! Now run: python manage.py migrate" -ForegroundColor Cyan
