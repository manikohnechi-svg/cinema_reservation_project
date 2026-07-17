from django.db import models
from django.conf import settings


class Transaction(models.Model):
    """مدل ثبت تراکنش‌های کیف پول"""

    class Type(models.TextChoices):
        CHARGE = 'charge', 'شارژ کیف پول'
        PURCHASE = 'purchase', 'خرید بلیط'
        REFUND_CUSTOMER = 'refund_customer', 'بازگشت وجه (لغو مشتری)'
        REFUND_ADMIN = 'refund_admin', 'بازگشت وجه (لغو ادمین)'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,#AUTH_USER_MODEL = 'accounts.User'
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='کاربر',
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        verbose_name='نوع تراکنش',
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        verbose_name='مبلغ (تومان)',
    )
    balance_after = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        verbose_name='موجودی پس از تراکنش',
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='توضیحات',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,#zaman feli moghe sakhte shdn record(yebar sakhte mishe)
        verbose_name='تاریخ تراکنش',
    )

    class Meta:
        verbose_name = 'تراکنش'
        verbose_name_plural = 'تراکنش‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_transaction_type_display()} | {self.amount:,} ت | {self.user}"

    # ─── متدهای کمکی برای ثبت تراکنش ───

    @classmethod
    def log_charge(cls, user, amount):
        """ثبت لاگ شارژ کیف پول"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.CHARGE,
            amount=amount,
            balance_after=user.wallet_balance,
            description=f'شارژ کیف پول — {amount:,} تومان',
        )

    @classmethod
    def log_purchase(cls, user, amount, tracking_code=''):
        """ثبت لاگ خرید بلیط"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.PURCHASE,
            amount=amount,
            balance_after=user.wallet_balance,#beshe hmaon mablaghi ke bood
            description=f'خرید بلیط — کد پیگیری: {tracking_code}',
        )

    @classmethod
    def log_refund_customer(cls, user, amount, tracking_code=''):
        """ثبت لاگ بازگشت وجه (لغو توسط مشتری)"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.REFUND_CUSTOMER,
            amount=amount,
            balance_after=user.wallet_balance,
            description=f'بازگشت وجه (لغو مشتری) — کد پیگیری: {tracking_code}',
        )

    @classmethod
    def log_refund_admin(cls, user, amount, tracking_code=''):
        """ثبت لاگ بازگشت وجه (لغو توسط ادمین)"""
        return cls.objects.create(
            user=user,
            transaction_type=cls.Type.REFUND_ADMIN,
            amount=amount,
            balance_after=user.wallet_balance,
            description=f'بازگشت وجه (لغو ادمین) — کد پیگیری: {tracking_code}',
        )
