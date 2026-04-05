"""
M-Pesa Daraja API Service
Handles STK Push (Lipa Na M-Pesa Online)
"""
import base64
import requests
import json
from datetime import datetime
from django.conf import settings


class MpesaService:
    def __init__(self):
        if settings.MPESA_ENV == 'production':
            self.base_url = 'https://api.safaricom.co.ke'
        else:
            self.base_url = 'https://sandbox.safaricom.co.ke'

        self.consumer_key = settings.MPESA_CONSUMER_KEY
        self.consumer_secret = settings.MPESA_CONSUMER_SECRET
        self.shortcode = settings.MPESA_SHORTCODE
        self.passkey = settings.MPESA_PASSKEY
        self.callback_url = settings.MPESA_CALLBACK_URL

    def get_access_token(self):
        """Get OAuth access token from Safaricom."""
        url = f'{self.base_url}/oauth/v1/generate?grant_type=client_credentials'
        credentials = base64.b64encode(
            f'{self.consumer_key}:{self.consumer_secret}'.encode()
        ).decode()
        headers = {'Authorization': f'Basic {credentials}'}

        try:
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json().get('access_token')
        except requests.exceptions.RequestException as e:
            raise Exception(f'Failed to get M-Pesa access token: {str(e)}')

    def generate_password(self):
        """Generate STK push password."""
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        raw = f'{self.shortcode}{self.passkey}{timestamp}'
        password = base64.b64encode(raw.encode()).decode()
        return password, timestamp

    def stk_push(self, phone_number, amount, order_number, description='BlockBuy Payment'):
        """
        Initiate STK Push to customer's phone.
        phone_number: 254XXXXXXXXX format
        amount: integer or float
        """
        access_token = self.get_access_token()
        password, timestamp = self.generate_password()

        # Normalize phone number
        phone = str(phone_number).strip().replace('+', '')
        if phone.startswith('0'):
            phone = '254' + phone[1:]
        elif not phone.startswith('254'):
            phone = '254' + phone

        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
        }

        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': int(amount),
            'PartyA': phone,
            'PartyB': self.shortcode,
            'PhoneNumber': phone,
            'CallBackURL': self.callback_url,
            'AccountReference': order_number,
            'TransactionDesc': description,
        }

        url = f'{self.base_url}/mpesa/stkpush/v1/processrequest'
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f'STK Push failed: {str(e)}')

    def query_transaction(self, checkout_request_id):
        """Query the status of an STK push transaction."""
        access_token = self.get_access_token()
        password, timestamp = self.generate_password()

        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
        }

        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'CheckoutRequestID': checkout_request_id,
        }

        url = f'{self.base_url}/mpesa/stkpushquery/v1/query'
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f'Transaction query failed: {str(e)}')