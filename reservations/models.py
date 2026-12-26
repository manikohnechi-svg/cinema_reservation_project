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
        CONFIRMED = 'confirmed', 'Confirmed'
        CANCELLED = 'cancelled', 'Cancelled by customer'
        CANCELLED_BY_ADMIN = 'cancelled_admin', 'Cancelled by cinema'   # ← اضافه شد

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reservations',
        verbose_name='Customer'
    )
    screening = models.ForeignKey(
        Screening,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservations',
        verbose_name='Screening'
    )

    # ─── فیلدهای اسنپ‌شات ───
    snapshot_movie_title = models.CharField(
        max_length=255, blank=True, default='',
        verbose_name='Film (saved copy)'
    )
    snapshot_cinema_name = models.CharField(
        max_length=255, blank=True, default='',
        verbose_name='Cinema (saved copy)'
    )
    snapshot_date = models.DateField(
        null=True, blank=True,
        verbose_name='Show date (saved copy)'
    )
    snapshot_start_time = models.TimeField(
        null=True, blank=True,
        verbose_name='Start time (saved copy)'
    )

    seat_count = models.PositiveIntegerField(
        default=1,
        verbose_name='Seats'
    )
    total_price = models.PositiveIntegerField(
        default=0,
        verbose_name='Total (Toman)'
    )
    status = models.CharField(
        max_length=20,               # ← از 10 به 20 تغییر کرد (cancelled_admin = 15 کاراکتر)
        choices=Status.choices,
        default=Status.CONFIRMED,
        verbose_name='Status'
    )
    tracking_code = models.CharField(
        max_length=8,
        unique=True,
        editable=False,
        verbose_name='Tracking code'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Booked'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Updated'
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Cancelled'
    )
    cancel_reason = models.CharField(
        max_length=100,
        blank=True,
        default='',
        verbose_name='Reason for cancelling'
    )

    class Meta:
        verbose_name = 'Booking'
        verbose_name_plural = 'Bookings'
        ordering = ['-created_at']

    def __str__(self):
        movie = self.snapshot_movie_title or (self.screening.movie.title if self.screening else '---')
        return f"Booking #{self.pk} ({self.tracking_code}) - {self.user} - {movie}"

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
                raise ValidationError('Choose a screening.')
            if not self.screening.is_active:
                raise ValidationError('This screening is not on sale.')
            if self.screening.is_past:
                raise ValidationError('This screening has already started.')
            if self.seat_count > self.screening.remaining_capacity:
                raise ValidationError(
                    f'Not enough seats. Seats left: {self.screening.remaining_capacity}.'
                )
            total = self.seat_count * self.screening.price
            if self.user.wallet_balance < total:
                raise ValidationError(
                    f'Your wallet is short. This booking costs {total:,} Toman '
                    f'and you have {self.user.wallet_balance:,} Toman.'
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

    def cancel_reservation(self, reason='Cancelled by the customer'):
        """لغو رزرو توسط مشتری — برگشت پول + آزاد شدن صندلی"""
        from django.utils import timezone as tz

        if self.status != self.Status.CONFIRMED:
            raise ValidationError('This booking is already cancelled.')

        self.user.refresh_from_db(fields=['wallet_balance'])  # موجودی تازه؛ شاید رزرو دیگری همین الان برگشته باشد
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

    def cancel_by_admin(self, reason='Cancelled by the cinema'):
        """لغو رزرو توسط ادمین — برگشت پول + آرشیو اطلاعات"""
        from django.utils import timezone as tz

        if self.status != self.Status.CONFIRMED:
            return False

        self.user.refresh_from_db(fields=['wallet_balance'])  # موجودی تازه؛ شاید رزرو دیگری همین الان برگشته باشد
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
