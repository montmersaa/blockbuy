from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .models import Payment
from orders.models import Order
import requests
import base64
import json
import hmac
import hashlib
from datetime import datetime


# ── M-Pesa helpers ───────────────────────────────────────────

def get_mpesa_token():
    url = 'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'
    credentials = base64.b64encode(
        f'{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}'.encode()
    ).decode()
    response = requests.get(url, headers={'Authorization': f'Basic {credentials}'}, timeout=30)
    response.raise_for_status()
    return response.json().get('access_token')


def send_stk_push(phone, amount, order_number, payment_id):
    token = get_mpesa_token()
    shortcode = settings.MPESA_SHORTCODE
    passkey   = settings.MPESA_PASSKEY
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password  = base64.b64encode(f'{shortcode}{passkey}{timestamp}'.encode()).decode()

    phone = str(phone).strip().replace('+', '').replace(' ', '')
    if phone.startswith('0'):
        phone = '254' + phone[1:]
    elif not phone.startswith('254'):
        phone = '254' + phone

    payload = {
        'BusinessShortCode': shortcode,
        'Password': password,
        'Timestamp': timestamp,
        'TransactionType': 'CustomerPayBillOnline',
        'Amount': int(float(str(amount))),
        'PartyA': phone,
        'PartyB': shortcode,
        'PhoneNumber': phone,
        'CallBackURL': settings.MPESA_CALLBACK_URL,
        'AccountReference': order_number,
        'TransactionDesc': f'BlockBuy Order {order_number}',
    }

    response = requests.post(
        'https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest',
        json=payload,
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'},
        timeout=30
    )
    response.raise_for_status()
    return response.json()


# ── Coinbase Commerce helpers ─────────────────────────────────

def create_coinbase_charge(order):
    """Create a Coinbase Commerce charge and return the hosted_url."""
    api_key = settings.COINBASE_COMMERCE_API_KEY
    amount_usd = round(float(order.total_amount) / 129, 2)  # KES to USD

    payload = {
        'name': f'BlockBuy Order {order.order_number}',
        'description': f'Payment for BlockBuy order {order.order_number}',
        'pricing_type': 'fixed_price',
        'local_price': {
            'amount': str(amount_usd),
            'currency': 'USD',
        },
        'metadata': {
            'order_id': str(order.id),
            'order_number': order.order_number,
            'customer_email': order.shipping_email,
        },
        'redirect_url': f'{settings.SITE_URL}/payments/coinbase/success/{order.id}/',
        'cancel_url': f'{settings.SITE_URL}/payments/failed/{order.id}/',
    }

    response = requests.post(
        'https://api.commerce.coinbase.com/charges',
        json=payload,
        headers={
            'X-CC-Api-Key': api_key,
            'X-CC-Version': '2018-03-22',
            'Content-Type': 'application/json',
        },
        timeout=30
    )
    response.raise_for_status()
    return response.json()


# ── Views ─────────────────────────────────────────────────────

@login_required
def payment_initiate(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if request.method == 'POST':
        method = request.POST.get('payment_method', 'mpesa')
        order.payment_method = method
        order.save()
        if method == 'mpesa':
            return redirect('mpesa_payment', order_id=order.id)
        else:
            return redirect('coinbase_payment', order_id=order.id)
    return render(request, 'payments/payment_initiate.html', {'order': order})


@login_required
def mpesa_payment(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    payment, created = Payment.objects.get_or_create(
        order=order,
        defaults={'user': request.user, 'method': 'mpesa', 'amount': order.total_amount}
    )

    phone = (
        request.POST.get('phone') or
        order.shipping_phone or
        request.user.phone_number or ''
    )

    error = None
    if phone:
        try:
            result = send_stk_push(phone, order.total_amount, order.order_number, payment.id)
            if result.get('ResponseCode') == '0':
                payment.phone_number = phone
                payment.checkout_request_id = result.get('CheckoutRequestID', '')
                payment.status = 'pending'
                payment.save()
                print(f"STK push sent. CheckoutRequestID: {payment.checkout_request_id}")
            else:
                error = result.get('errorMessage') or result.get('ResponseDescription', 'STK push failed.')
        except Exception as e:
            error = str(e)
    else:
        error = 'Please enter your M-Pesa phone number below.'

    return render(request, 'payments/mpesa_waiting.html', {
        'payment': payment, 'order': order, 'phone': phone, 'error': error,
    })


@login_required
def mpesa_check_status(request, payment_id):
    payment = get_object_or_404(Payment, id=payment_id)
    return JsonResponse({'status': payment.status})


@login_required
def coinbase_payment(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    payment, _ = Payment.objects.get_or_create(
        order=order,
        defaults={'user': request.user, 'method': 'coinbase', 'amount': order.total_amount}
    )

    error = None
    charge_url = None

    try:
        charge_data = create_coinbase_charge(order)
        charge = charge_data.get('data', {})
        charge_url = charge.get('hosted_url')
        payment.coinbase_charge_id = charge.get('id', '')
        payment.status = 'pending'
        payment.save()
        # Redirect straight to Coinbase hosted page
        return redirect(charge_url)
    except Exception as e:
        error = f'Could not create Coinbase charge: {str(e)}'
        print(f"COINBASE ERROR: {e}")

    return render(request, 'payments/coinbase_waiting.html', {
        'payment': payment, 'order': order, 'error': error,
    })


@login_required
def coinbase_success(request, order_id):
    """User redirected here after paying on Coinbase hosted page."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'payments/coinbase_waiting.html', {
        'order': order,
        'message': 'Payment submitted! We are waiting for blockchain confirmation.',
    })


@login_required
def payment_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'payments/payment_success.html', {'order': order})


@login_required
def payment_failed(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'payments/payment_failed.html', {'order': order})


# ── Webhooks ──────────────────────────────────────────────────

@csrf_exempt
def mpesa_webhook(request):
    try:
        body = request.body.decode('utf-8')
        print(f"MPESA WEBHOOK: {body}")
        data = json.loads(body)
        callback = data.get('Body', {}).get('stkCallback', {})
        checkout_id = callback.get('CheckoutRequestID')
        result_code = callback.get('ResultCode')
        print(f"CheckoutRequestID: {checkout_id}, ResultCode: {result_code}")

        if checkout_id:
            try:
                payment = Payment.objects.get(checkout_request_id=checkout_id)
                if result_code == 0:
                    items = {
                        i['Name']: i.get('Value')
                        for i in callback.get('CallbackMetadata', {}).get('Item', [])
                    }
                    payment.transaction_id = str(items.get('MpesaReceiptNumber', ''))
                    payment.status = 'paid'
                    payment.raw_response = data
                    payment.save()
                    payment.order.payment_status = 'paid'
                    payment.order.status = 'confirmed'
                    payment.order.save()
                    print(f"Payment {payment.id} marked PAID. Receipt: {payment.transaction_id}")
                else:
                    payment.status = 'failed'
                    payment.raw_response = data
                    payment.save()
                    print(f"Payment failed. ResultCode: {result_code}")
            except Payment.DoesNotExist:
                print(f"No payment with checkout_request_id: {checkout_id}")
    except Exception as e:
        print(f"MPESA WEBHOOK ERROR: {e}")

    return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})


@csrf_exempt
def coinbase_webhook(request):
    """Handle Coinbase Commerce webhook events."""
    webhook_secret = settings.COINBASE_WEBHOOK_SECRET
    sig_header = request.headers.get('X-CC-Webhook-Signature', '')

    try:
        body = request.body.decode('utf-8')
        print(f"COINBASE WEBHOOK: {body[:200]}")

        # Verify signature
        expected_sig = hmac.new(
            webhook_secret.encode('utf-8'),
            body.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_sig, sig_header):
            print("COINBASE: Invalid webhook signature")
            return JsonResponse({'error': 'Invalid signature'}, status=400)

        data = json.loads(body)
        event_type = data.get('event', {}).get('type', '')
        charge_data = data.get('event', {}).get('data', {})
        charge_id = charge_data.get('id', '')
        metadata = charge_data.get('metadata', {})
        order_id = metadata.get('order_id')

        print(f"COINBASE EVENT: {event_type}, charge: {charge_id}, order: {order_id}")

        if event_type in ('charge:confirmed', 'charge:resolved') and order_id:
            try:
                payment = Payment.objects.get(coinbase_charge_id=charge_id)
                payment.status = 'paid'
                payment.transaction_id = charge_id
                payment.raw_response = data
                payment.save()
                payment.order.payment_status = 'paid'
                payment.order.status = 'confirmed'
                payment.order.save()
                print(f"Coinbase payment confirmed for order {order_id}")
            except Payment.DoesNotExist:
                # Try finding by order
                try:
                    order = Order.objects.get(id=order_id)
                    payment = Payment.objects.get(order=order)
                    payment.status = 'paid'
                    payment.coinbase_charge_id = charge_id
                    payment.transaction_id = charge_id
                    payment.raw_response = data
                    payment.save()
                    order.payment_status = 'paid'
                    order.status = 'confirmed'
                    order.save()
                    print(f"Coinbase payment confirmed via order lookup")
                except Exception as e:
                    print(f"COINBASE: Could not find payment: {e}")

        elif event_type == 'charge:failed':
            try:
                payment = Payment.objects.get(coinbase_charge_id=charge_id)
                payment.status = 'failed'
                payment.save()
            except Payment.DoesNotExist:
                pass

    except Exception as e:
        print(f"COINBASE WEBHOOK ERROR: {e}")

    return JsonResponse({'status': 'ok'})

