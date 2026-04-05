"""
Webhook handlers for M-Pesa and Coinbase callbacks.
Endpoints under /webhooks/
"""
import json
import logging
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponse
from django.conf import settings

from apps.orders.models import Order, DeliveryTracking
from apps.payments.models import Payment
from services.coinbase_service import CoinbaseService

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def mpesa_callback(request):
    """
    M-Pesa STK Push callback endpoint.
    Safaricom posts transaction results here.
    """
    try:
        data = json.loads(request.body)
        logger.info(f'M-Pesa callback received: {data}')

        body = data.get('Body', {})
        stk_callback = body.get('stkCallback', {})

        checkout_request_id = stk_callback.get('CheckoutRequestID')
        result_code = stk_callback.get('ResultCode')
        result_desc = stk_callback.get('ResultDesc', '')

        if not checkout_request_id:
            return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Invalid payload'})

        try:
            payment = Payment.objects.get(mpesa_checkout_request_id=checkout_request_id)
        except Payment.DoesNotExist:
            logger.warning(f'Payment not found for CheckoutRequestID: {checkout_request_id}')
            return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})

        if result_code == 0:
            # Extract M-Pesa receipt from callback metadata
            callback_metadata = stk_callback.get('CallbackMetadata', {})
            items = callback_metadata.get('Item', [])
            receipt_number = ''
            for item in items:
                if item.get('Name') == 'MpesaReceiptNumber':
                    receipt_number = item.get('Value', '')
                    break

            payment.status = 'completed'
            payment.mpesa_receipt_number = receipt_number
            payment.transaction_id = receipt_number
            payment.raw_response = data
            payment.save()

            # Mark order as paid
            order = payment.order
            order.payment_status = 'paid'
            order.status = 'confirmed'
            order.save()

            DeliveryTracking.objects.create(
                order=order,
                status='Payment Confirmed',
                description=f'M-Pesa payment confirmed. Receipt: {receipt_number}',
            )
            logger.info(f'Order {order.order_number} paid via M-Pesa. Receipt: {receipt_number}')

        else:
            payment.status = 'failed'
            payment.raw_response = data
            payment.save()
            logger.info(f'M-Pesa payment failed: {result_desc}')

        return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})

    except json.JSONDecodeError:
        return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f'M-Pesa webhook error: {str(e)}')
        return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Internal error'}, status=500)


@csrf_exempt
@require_POST
def coinbase_webhook(request):
    """
    Coinbase Commerce webhook endpoint.
    Handles charge confirmed, failed, expired events.
    """
    signature = request.headers.get('X-CC-Webhook-Signature', '')

    service = CoinbaseService()
    if not service.verify_webhook_signature(request.body, signature):
        logger.warning('Invalid Coinbase webhook signature')
        return HttpResponse('Invalid signature', status=400)

    try:
        data = json.loads(request.body)
        event = data.get('event', {})
        event_type = event.get('type', '')
        charge_data = event.get('data', {})

        logger.info(f'Coinbase webhook: {event_type}')

        charge_id = charge_data.get('id', '')
        metadata = charge_data.get('metadata', {})
        order_id = metadata.get('order_id')

        if not order_id:
            return HttpResponse('OK', status=200)

        try:
            payment = Payment.objects.get(coinbase_charge_id=charge_id)
        except Payment.DoesNotExist:
            logger.warning(f'Payment not found for Coinbase charge: {charge_id}')
            return HttpResponse('OK', status=200)

        if event_type == 'charge:confirmed':
            payment.status = 'completed'
            payment.transaction_id = charge_id
            payment.raw_response = data
            payment.save()

            order = payment.order
            order.payment_status = 'paid'
            order.status = 'confirmed'
            order.save()

            DeliveryTracking.objects.create(
                order=order,
                status='Payment Confirmed',
                description=f'Crypto payment confirmed via Coinbase. Charge: {charge_id}',
            )

        elif event_type in ('charge:failed', 'charge:expired'):
            payment.status = 'failed'
            payment.raw_response = data
            payment.save()

        return HttpResponse('OK', status=200)

    except json.JSONDecodeError:
        return HttpResponse('Invalid JSON', status=400)
    except Exception as e:
        logger.error(f'Coinbase webhook error: {str(e)}')
        return HttpResponse('Error', status=500)