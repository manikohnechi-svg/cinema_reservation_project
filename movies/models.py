from django.db import models
from django.core.validators import MinValueValidator


class Genre(models.Model):
    """ژانر فیلم - جدول جداگانه برای انتخاب از لیست"""
    name = models.CharField(max_length=100, unique=True, verbose_name='نام ژانر')

    class Meta:
        verbose_name = 'ژانر'
        verbose_name_plural = 'ژانرها'
        ordering = ['name']

    def __str__(self):
        return self.name


class Movie(models.Model):
    title = models.CharField(max_length=200, verbose_name='عنوان فیلم')
    summary = models.TextField(verbose_name='خلاصه داستان')
    genre = models.ForeignKey(
        Genre,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movies',
        verbose_name='ژانر'
    )
    director = models.CharField(max_length=200, verbose_name='کارگردان')
    cast = models.CharField(max_length=500, verbose_name='بازیگران اصلی',
                            help_text='نام بازیگران را با کاما جدا کنید')
    duration = models.PositiveIntegerField(
        verbose_name='مدت زمان (دقیقه)',
        help_text='مدت زمان فیلم را بر حسب دقیقه وارد کنید',
        validators=[MinValueValidator(1, message='مدت زمان فیلم باید حداقل ۱ دقیقه باشد.')],
    )
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاریخ بروزرسانی')

    class Meta:
        verbose_name = 'فیلم'
        verbose_name_plural = 'فیلم‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def duration_display(self):
        """نمایش مدت زمان به فرمت ساعت و دقیقه"""
        if not self.duration:
            return '—'
        hours, minutes = divmod(self.duration, 60)
        if hours > 0 and minutes > 0:
            return f'{hours} ساعت و {minutes} دقیقه'
        elif hours > 0:
            return f'{hours} ساعت'
        else:
            return f'{minutes} دقیقه'
