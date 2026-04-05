from django import forms
from .models import Order


class CheckoutForm(forms.ModelForm):
    PAYMENT_CHOICES = (
        ('mpesa', 'M-Pesa'),
        ('coinbase', 'Crypto (Coinbase)'),
    )
    payment_method = forms.ChoiceField(choices=PAYMENT_CHOICES, widget=forms.RadioSelect)

    class Meta:
        model = Order
        fields = ('shipping_name', 'shipping_email', 'shipping_phone',
                  'shipping_address', 'shipping_city', 'shipping_country', 'notes', 'payment_method')
        widgets = {
            'shipping_address': forms.Textarea(attrs={'rows': 2}),
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Any special instructions?'}),
        }