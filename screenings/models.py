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
        verbose_name='Film'
    )
    cinema = models.ForeignKey(
        Cinema,
        on_delete=models.CASCADE,
        related_name='screenings',
        verbose_name='Cinema'
    )
    showtime = models.ForeignKey(
        ShowTime,
        on_delete=models.CASCADE,
        related_name='screenings',
        verbose_name='Time slot'
    )
    date = models.DateField(
        verbose_name='Show date'
    )
    price = models.PositiveIntegerField(
        verbose_name='Ticket price (Toman)',
        default=50000
    )
    capacity = models.PositiveIntegerField(
        verbose_name='Seats on sale',
        help_text='Leave empty to sell every seat in the hall.',
        blank=True,
        null=True
    )
    reserved_seats = models.PositiveIntegerField(
        verbose_name='Seats booked',
        default=0
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Active'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Screening'
        verbose_name_plural = 'Screenings'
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
        now = timezone.localtime()  # ساعت تهران، نه UTC
        if self.date < now.date():
            return True
        if self.date == now.date() and self.start_time < now.time():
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
                    'showtime': 'That time slot belongs to another cinema.'
                })

        if self.capacity and self.cinema_id:
            cinema_cap = self.cinema.capacity
            if self.capacity > cinema_cap:
                raise ValidationError({
                    'capacity': f'This hall has {cinema_cap} seats. You cannot sell more than that.'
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
                    f'These screenings overlap. “{screening.movie.title}” runs from '
                    f'{existing_start_str} to {existing_end_str} at {self.cinema.name}, '
                    f'and yours would run from {new_start_str} to {new_end_str}. '
                    f'Choose another time slot.'
                )

    def validate_unique(self, exclude=None):
        try:
            super().validate_unique(exclude)
        except ValidationError:
            raise ValidationError(
                'This cinema already has a screening in that slot on that date.'
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
