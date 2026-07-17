from django.db import models
from django.core.validators import MinValueValidator


class Cinema(models.Model):
    name = models.CharField(max_length=200, verbose_name='نام سینما')
    city = models.CharField(max_length=100, verbose_name='شهر')
    address = models.TextField(verbose_name='آدرس')
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='تلفن')
    image = models.ImageField(upload_to='cinemas/', blank=True, null=True, verbose_name='تصویر سینما')
    capacity = models.PositiveIntegerField(
        verbose_name='ظرفیت سالن',
        default=100,
        validators=[MinValueValidator(1, message='ظرفیت سالن باید حداقل ۱ نفر باشد.')]
    )
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')

    class Meta:
        verbose_name = 'سینما'
        verbose_name_plural = 'سینماها'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.city}"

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
        verbose_name='سینما'
    )
    time = models.TimeField(verbose_name='ساعت سانس')
    label = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='عنوان سانس',
        help_text='مثلاً: سانس صبح، سانس عصر، سانس شب'
    )
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'سانس'
        verbose_name_plural = 'سانس‌ها'
        ordering = ['time']
        unique_together = ['cinema', 'time']

    def __str__(self):
        label_str = f" ({self.label})" if self.label else ""
        return f"{self.cinema.name} — {self.time.strftime('%H:%M')}{label_str}"
