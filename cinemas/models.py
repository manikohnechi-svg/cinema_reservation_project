from django.db import models
from django.core.validators import MinValueValidator


class Cinema(models.Model):
    name = models.CharField(max_length=200, verbose_name='Cinema name')
    city = models.CharField(max_length=100, verbose_name='City')
    address = models.TextField(verbose_name='Address')
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='Phone')
    image = models.ImageField(upload_to='cinemas/', blank=True, null=True, verbose_name='Photo')
    capacity = models.PositiveIntegerField(
        verbose_name='Seats in the hall',
        default=100,
        validators=[MinValueValidator(1, message='A hall needs at least 1 seat.')]
    )
    is_active = models.BooleanField(default=True, verbose_name='Active')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Created')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated')

    class Meta:
        verbose_name = 'Cinema'
        verbose_name_plural = 'Cinemas'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.city}"

    @property
    def facade_style(self):
        """رنگ نمای نقاشی‌شده (۰ تا ۲) برای سینماهایی که عکس ندارند"""
        return (self.pk or 0) % 3

    @property
    def active_showtimes(self):
        return self.showtimes.filter(is_active=True).order_by('time')

    @property
    def showtime_count(self):
        return self.showtimes.filter(is_active=True).count()


class ShowTime(models.Model):
    cinema = models.ForeignKey(
        Cinema,
        on_delete=models.CASCADE,
        related_name='showtimes',
        verbose_name='Cinema'
    )
    time = models.TimeField(verbose_name='Start time')
    label = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Slot name',
        help_text='For example: Matinee, Evening, Late show'
    )
    is_active = models.BooleanField(default=True, verbose_name='Active')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Time slot'
        verbose_name_plural = 'Time slots'
        ordering = ['time']
        unique_together = ['cinema', 'time']

    def __str__(self):
        label_str = f" ({self.label})" if self.label else ""
        return f"{self.cinema.name}, {self.time.strftime('%H:%M')}{label_str}"
