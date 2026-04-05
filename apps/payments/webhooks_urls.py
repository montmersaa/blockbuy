from django.urls import path
from .webhooks import mpesa_callback, coinbase_webhook

urlpatterns = [
    path('mpesa/callback/', mpesa_callback, name='mpesa_callback'),
    path('coinbase/callback/', coinbase_webhook, name='coinbase_webhook'),
]