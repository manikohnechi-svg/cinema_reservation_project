from django.contrib import admin
from .models import Transaction
#

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'transaction_type', 'amount', 'balance_after', 'created_at')
    list_filter = ('transaction_type', 'created_at')
    search_fields = ('user__phone_number', 'user__first_name', 'user__last_name', 'description')
    readonly_fields = ('user', 'transaction_type', 'amount', 'balance_after', 'description', 'created_at')
    ordering = ('-created_at',)
