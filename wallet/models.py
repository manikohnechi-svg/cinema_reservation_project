from django.db import models
from django.conf import settings


class Transaction(models.Model):
    """مدل ثبت تراکنش‌های کیف پول"""

    class Type(models.TextChoices):
        CHARGE = 'charge', 'Top-up'
        PURCHASE = 'purchase', 'Tickets'
        REFUND_CUSTOMER = 'refund_customer', 'Refund (customer cancelled)'
        REFUND_ADMIN = 'refund_admin', 'Refund (cinema cancelled)'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,#AUTH_USER_MODEL = 'accounts.User'
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='Customer',
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        verbose_name='Type',
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        verbose_name='Amount (Toman)',
    )
    balance_after = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        verbose_name='Balance after',
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Details',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,#zaman feli moghe sakhte shdn record(yebar sakhte mishe)
        verbose_name='Date',
    )

    class Meta:
        verbose_name = 'Transaction'
        verbose_name_plural = 'Transactions'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_transaction_type_display()} | {self.amount:,} Toman | {self.user}"

    # ─── متدهای کمکی برای ثبت تراکنش ───

    @classmethod
    def log_charge(cls, user, amount):
        """ثبت لاگ شارژ کیف پول"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.CHARGE,
            amount=amount,
            balance_after=user.wallet_balance,
            description=f'Wallet top-up of {amount:,} Toman',
        )

    @classmethod
    def log_purchase(cls, user, amount, tracking_code=''):
        """ثبت لاگ خرید بلیط"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.PURCHASE,
            amount=amount,
            balance_after=user.wallet_balance,#beshe hmaon mablaghi ke bood
            description=f'Booking {tracking_code}',
        )

    @classmethod
    def log_refund_customer(cls, user, amount, tracking_code=''):
        """ثبت لاگ بازگشت وجه (لغو توسط مشتری)"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.REFUND_CUSTOMER,
            amount=amount,
            balance_after=user.wallet_balance,
            description=f'Refund for booking {tracking_code}',
        )

    @classmethod
    def log_refund_admin(cls, user, amount, tracking_code=''):
        """ثبت لاگ بازگشت وجه (لغو توسط ادمین)"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.REFUND_ADMIN,
            amount=amount,
            balance_after=user.wallet_balance,
            description=f'Refund for booking {tracking_code}',
        )
