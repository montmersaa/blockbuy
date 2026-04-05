from django.contrib import admin
from .models import Payment

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('order', 'user', 'method', 'status', 'amount', 'created_at')
    list_filter = ('method', 'status')
    search_fields = ('order__order_number', 'user__username', 'transaction_id', 'mpesa_receipt_number')
    readonly_fields = ('raw_response',)