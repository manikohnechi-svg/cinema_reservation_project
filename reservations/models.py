import uuid
import string
import random
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from screenings.models import Screening


def generate_tracking_code():
    """تولید کد پیگیری یونیک ۸ کاراکتری (حروف بزرگ + اعداد)"""
    chars = string.ascii_uppercase + string.digits
    while True:
        code = ''.join(random.choices(chars, k=8))
        if not Reservation.objects.filter(tracking_code=code).exists():
            return code


class Reservation(models.Model):
    """مدل رزرو بلیط سینما"""

    class Status(models.TextChoices):
        CONFIRMED = 'confirmed', 'تأیید شده'
        CANCELLED = 'cancelled', 'لغو شده توسط مشتری'
        CANCELLED_BY_ADMIN = 'cancelled_admin', 'لغو شده توسط سینما'   # ← اضافه شد

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reservations',
        verbose_name='کاربر'
    )
    screening = models.ForeignKey(
        Screening,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservations',
        verbose_name='برنامه اکران'
    )

    # ─── فیلدهای اسنپ‌شات ───
    snapshot_movie_title = models.CharField(
        max_length=255, blank=True, default='',
        verbose_name='نام فیلم (ذخیره شده)'
    )
    snapshot_cinema_name = models.CharField(
        max_length=255, blank=True, default='',
        verbose_name='نام سینما (ذخیره شده)'
    )
    snapshot_date = models.DateField(
        null=True, blank=True,
        verbose_name='تاریخ نمایش (ذخیره شده)'
    )
    snapshot_start_time = models.TimeField(
        null=True, blank=True,
        verbose_name='ساعت شروع (ذخیره شده)'
    )

    seat_count = models.PositiveIntegerField(
        default=1,
        verbose_name='تعداد صندلی'
    )
    total_price = models.PositiveIntegerField(
        default=0,
        verbose_name='مبلغ کل (تومان)'
    )
    status = models.CharField(
        max_length=20,               # ← از 10 به 20 تغییر کرد (cancelled_admin = 15 کاراکتر)
        choices=Status.choices,
        default=Status.CONFIRMED,
        verbose_name='وضعیت'
    )
    tracking_code = models.CharField(
        max_length=8,
        unique=True,
        editable=False,
        verbose_name='کد پیگیری'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ رزرو'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین بروزرسانی'
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='تاریخ لغو'
    )
    cancel_reason = models.CharField(
        max_length=100,
        blank=True,
        default='',
        verbose_name='دلیل لغو'
    )

    class Meta:
        verbose_name = 'رزرو'
        verbose_name_plural = 'رزروها'
        ordering = ['-created_at']

    def __str__(self):
        movie = self.snapshot_movie_title or (self.screening.movie.title if self.screening else '---')
        return f"رزرو #{self.pk} ({self.tracking_code}) - {self.user} - {movie}"

    # ─── پراپرتی‌های امن ───
    @property
    def movie_title(self):
        if self.screening:
            return self.screening.movie.title
        return self.snapshot_movie_title or '---'

    @property
    def cinema_name(self):
        if self.screening:
            return self.screening.cinema.name
        return self.snapshot_cinema_name or '---'

    @property
    def display_date(self):
        if self.screening:
            return self.screening.date
        return self.snapshot_date

    @property
    def display_start_time(self):
        if self.screening:
            return self.screening.start_time
        return self.snapshot_start_time

    def clean(self):
        super().clean()
        if not self.pk:
            if not self.screening:
                raise ValidationError('برنامه اکران انتخاب نشده است.')
            if not self.screening.is_active:
                raise ValidationError('این برنامه اکران غیرفعال است.')
            if self.screening.is_past:
                raise ValidationError('امکان رزرو برای سانس‌های گذشته وجود ندارد.')
            if self.seat_count > self.screening.remaining_capacity:
                raise ValidationError(
                    f'ظرفیت کافی نیست. فقط {self.screening.remaining_capacity} صندلی باقی مانده.'
                )
            total = self.seat_count * self.screening.price
            if self.user.wallet_balance < total:
                raise ValidationError(
                    f'موجودی کیف پول کافی نیست. '
                    f'مبلغ مورد نیاز: {total:,} تومان | '
                    f'موجودی شما: {self.user.wallet_balance:,} تومان'
                )

    def save(self, *args, **kwargs):
        if not self.tracking_code:
            self.tracking_code = generate_tracking_code()
        if not self.total_price and self.screening:
            self.total_price = self.seat_count * self.screening.price
        if self.screening and not self.snapshot_movie_title:
            self.snapshot_movie_title = self.screening.movie.title
            self.snapshot_cinema_name = self.screening.cinema.name
            self.snapshot_date = self.screening.date
            self.snapshot_start_time = self.screening.start_time
        super().save(*args, **kwargs)

    def confirm_reservation(self):
        """تأیید و اعمال رزرو — کسر از کیف پول + افزایش صندلی رزرو شده"""
        self.user.wallet_balance -= self.total_price
        self.user.save(update_fields=['wallet_balance'])
        self.screening.reserved_seats += self.seat_count
        self.screening.save(update_fields=['reserved_seats'])

    def cancel_reservation(self, reason='لغو توسط مشتری'):
        """لغو رزرو توسط مشتری — برگشت پول + آزاد شدن صندلی"""
        from django.utils import timezone as tz

        if self.status != self.Status.CONFIRMED:
            raise ValidationError('این رزرو قبلاً لغو شده است.')

        self.user.wallet_balance += self.total_price
        self.user.save(update_fields=['wallet_balance'])

        if self.screening:
            self.screening.reserved_seats = max(
                0, self.screening.reserved_seats - self.seat_count
            )
            self.screening.save(update_fields=['reserved_seats'])

        self.status = self.Status.CANCELLED           # ← cancelled
        self.cancelled_at = tz.now()
        self.cancel_reason = reason
        self.save(update_fields=['status', 'cancelled_at', 'cancel_reason', 'updated_at'])

    def cancel_by_admin(self, reason='لغو توسط سینما'):
        """لغو رزرو توسط ادمین — برگشت پول + آرشیو اطلاعات"""
        from django.utils import timezone as tz

        if self.status != self.Status.CONFIRMED:
            return False

        self.user.wallet_balance += self.total_price
        self.user.save(update_fields=['wallet_balance'])

        if self.screening:
            self.screening.reserved_seats = max(
                0, self.screening.reserved_seats - self.seat_count
            )
            self.screening.save(update_fields=['reserved_seats'])

        self.status = self.Status.CANCELLED_BY_ADMIN  # ← cancelled_admin ✅
        self.cancelled_at = tz.now()
        self.cancel_reason = reason
        self.save(update_fields=['status', 'cancelled_at', 'cancel_reason', 'updated_at'])

        return True
