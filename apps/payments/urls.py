from django.urls import path
from . import views

urlpatterns = [
    path('initiate/<int:order_id>/', views.payment_initiate, name='payment_initiate'),
    path('mpesa/<int:order_id>/', views.mpesa_payment, name='mpesa_payment'),
    path('mpesa/status/<int:payment_id>/', views.mpesa_check_status, name='mpesa_check_status'),
    path('coinbase/<int:order_id>/', views.coinbase_payment, name='coinbase_payment'),
    path('coinbase/success/<int:order_id>/', views.coinbase_success, name='coinbase_success'),
    path('success/<int:order_id>/', views.payment_success, name='payment_success'),
    path('failed/<int:order_id>/', views.payment_failed, name='payment_failed'),
    path('webhooks/mpesa/', views.mpesa_webhook, name='mpesa_callback'),
    path('webhooks/coinbase/', views.coinbase_webhook, name='coinbase_webhook'),
]
