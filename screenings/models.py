from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from cinemas.models import Cinema, ShowTime
from movies.models import Movie
from datetime import datetime, timedelta


class Screening(models.Model):
    """برنامه اکران = فیلم + سینما + سانس (تاریخ + ساعت سانس)"""

    movie = models.ForeignKey(
        Movie,
        on_delete=models.CASCADE,
        related_name='screenings',
        verbose_name='فیلم'
    )
    cinema = models.ForeignKey(
        Cinema,
        on_delete=models.CASCADE,
        related_name='screenings',
        verbose_name='سینما'
    )
    showtime = models.ForeignKey(
        ShowTime,
        on_delete=models.CASCADE,
        related_name='screenings',
        verbose_name='سانس'
    )
    date = models.DateField(
        verbose_name='تاریخ نمایش'
    )
    price = models.PositiveIntegerField(
        verbose_name='قیمت بلیط (تومان)',
        default=50000
    )
    capacity = models.PositiveIntegerField(
        verbose_name='ظرفیت این سانس',
        help_text='اگر خالی بماند، از ظرفیت سینما استفاده می‌شود.',
        blank=True,
        null=True
    )
    reserved_seats = models.PositiveIntegerField(
        verbose_name='صندلی‌های رزرو شده',
        default=0
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='فعال'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'برنامه اکران'
        verbose_name_plural = 'برنامه‌های اکران'
        ordering = ['date', 'showtime__time']
        unique_together = ['cinema', 'date', 'showtime']

    def __str__(self):
        return f"{self.movie.title} | {self.cinema.name} | {self.date} - {self.showtime.time.strftime('%H:%M')}"

    @property
    def start_time(self):
        """ساعت شروع = ساعت سانس"""
        return self.showtime.time

    @property
    def end_time(self):
        """ساعت پایان = ساعت شروع + مدت زمان فیلم"""
        if not self.movie or not self.movie.duration:
            return self.showtime.time
        start_dt = datetime.combine(datetime.today(), self.showtime.time)
        end_dt = start_dt + timedelta(minutes=self.movie.duration)
        return end_dt.time()

    @property
    def total_capacity(self):
        if self.capacity:
            return self.capacity
        return self.cinema.capacity

    @property
    def remaining_capacity(self):
        return self.total_capacity - self.reserved_seats

    @property
    def is_full(self):
        return self.remaining_capacity <= 0

    @property
    def is_past(self):
        today = timezone.now().date()
        if self.date < today:
            return True
        if self.date == today and self.start_time < timezone.now().time():
            return True
        return False

    @property
    def availability_percentage(self):
        if self.total_capacity == 0:
            return 100
        return int((self.reserved_seats / self.total_capacity) * 100)

    def get_time_range(self):
        start_dt = datetime.combine(datetime.today(), self.showtime.time)
        end_dt = start_dt + timedelta(minutes=self.movie.duration)
        return start_dt.time(), end_dt.time()

    def clean(self):
        super().clean()

        if self.showtime_id and self.cinema_id:
            if self.showtime.cinema_id != self.cinema_id:
                raise ValidationError({
                    'showtime': 'سانس انتخاب‌شده متعلق به این سینما نیست.'
                })

        if self.capacity and self.cinema_id:
            cinema_cap = self.cinema.capacity
            if self.capacity > cinema_cap:
                raise ValidationError({
                    'capacity': f'ظرفیت سانس نمی‌تواند از ظرفیت سینما ({cinema_cap} نفر) بیشتر باشد.'
                })

        if self.cinema_id and self.showtime_id and self.date and self.movie_id:
            self._check_overlap()

    def _check_overlap(self):
        new_start = datetime.combine(datetime.today(), self.showtime.time)
        new_end = new_start + timedelta(minutes=self.movie.duration)

        existing_screenings = Screening.objects.filter(
            cinema=self.cinema,
            date=self.date,
            is_active=True
        ).select_related('showtime', 'movie')

        if self.pk:
            existing_screenings = existing_screenings.exclude(pk=self.pk)

        for screening in existing_screenings:
            existing_start = datetime.combine(datetime.today(), screening.showtime.time)
            existing_end = existing_start + timedelta(minutes=screening.movie.duration)

            if new_start < existing_end and existing_start < new_end:
                existing_start_str = screening.showtime.time.strftime('%H:%M')
                existing_end_str = existing_end.strftime('%H:%M')
                new_start_str = self.showtime.time.strftime('%H:%M')
                new_end_str = new_end.strftime('%H:%M')
                raise ValidationError(
                    f'تداخل زمانی! '
                    f'فیلم «{screening.movie.title}» از ساعت {existing_start_str} تا {existing_end_str} '
                    f'در سینمای «{self.cinema.name}» در حال پخش است. '
                    f'بازه زمانی شما ({new_start_str} تا {new_end_str}) با این سانس تداخل دارد. '
                    f'لطفاً سانس دیگری انتخاب کنید.'
                )

    def validate_unique(self, exclude=None):
        try:
            super().validate_unique(exclude)
        except ValidationError:
            raise ValidationError(
                'برنامه اکران با این سینما، تاریخ نمایش و سانس قبلاً ثبت شده است.'
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
