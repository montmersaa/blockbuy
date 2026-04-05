"""
Coinbase Commerce Payment Service
"""
import hashlib
import hmac
import requests
from django.conf import settings


class CoinbaseService:
    BASE_URL = 'https://api.commerce.coinbase.com'

    def __init__(self):
        self.api_key = settings.COINBASE_COMMERCE_API_KEY
        self.webhook_secret = settings.COINBASE_WEBHOOK_SECRET
        self.headers = {
            'X-CC-Api-Key': self.api_key,
            'X-CC-Version': '2018-03-22',
            'Content-Type': 'application/json',
        }

    def create_charge(self, order, cancel_url, success_url):
        """
        Create a Coinbase Commerce charge for an order.
        Returns charge data including hosted_url for redirect.
        """
        payload = {
            'name': f'BlockBuy Order #{order.order_number}',
            'description': f'Payment for {order.items.count()} item(s)',
            'pricing_type': 'fixed_price',
            'local_price': {
                'amount': str(order.total_amount),
                'currency': 'KES',
            },
            'metadata': {
                'order_id': str(order.id),
                'order_number': order.order_number,
                'customer_id': str(order.user.id),
                'customer_email': order.shipping_email,
            },
            'redirect_url': success_url,
            'cancel_url': cancel_url,
        }

        try:
            response = requests.post(
                f'{self.BASE_URL}/charges',
                json=payload,
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json().get('data', {})
        except requests.exceptions.RequestException as e:
            raise Exception(f'Coinbase charge creation failed: {str(e)}')

    def get_charge(self, charge_id):
        """Retrieve charge details by ID."""
        try:
            response = requests.get(
                f'{self.BASE_URL}/charges/{charge_id}',
                headers=self.headers,
                timeout=30,
            )
            response.raise_for_status()
            return response.json().get('data', {})
        except requests.exceptions.RequestException as e:
            raise Exception(f'Get charge failed: {str(e)}')

    def verify_webhook_signature(self, payload_body, signature):
        """
        Verify that the webhook request came from Coinbase.
        payload_body: raw request body bytes
        signature: X-CC-Webhook-Signature header value
        """
        try:
            computed = hmac.new(
                self.webhook_secret.encode('utf-8'),
                payload_body,
                hashlib.sha256,
            ).hexdigest()
            return hmac.compare_digest(computed, signature)
        except Exception:
            return False