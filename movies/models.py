from django.db import models
from django.core.validators import MinValueValidator


class Genre(models.Model):
    """ژانر فیلم - جدول جداگانه برای انتخاب از لیست"""
    name = models.CharField(max_length=100, unique=True, verbose_name='Genre name')

    class Meta:
        verbose_name = 'Genre'
        verbose_name_plural = 'Genres'
        ordering = ['name']

    def __str__(self):
        return self.name


class Movie(models.Model):
    title = models.CharField(max_length=200, verbose_name='Title')
    summary = models.TextField(verbose_name='Story')
    genre = models.ForeignKey(
        Genre,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movies',
        verbose_name='Genre'
    )
    director = models.CharField(max_length=200, verbose_name='Director')
    cast = models.CharField(max_length=500, verbose_name='Cast',
                            help_text='Separate names with commas')
    duration = models.PositiveIntegerField(
        verbose_name='Running time (minutes)',
        help_text='In minutes, for example 120',
        validators=[MinValueValidator(1, message='A film runs for at least 1 minute.')],
    )
    poster = models.ImageField(
        upload_to='movies/posters/', blank=True, null=True,
        verbose_name='Poster', help_text='Portrait, 2:3. At least 800 × 1200 px looks best.'
    )
    backdrop = models.ImageField(
        upload_to='movies/backdrops/', blank=True, null=True,
        verbose_name='Slideshow image', help_text='Wide, at least 1800 px across. Leave the left side calm, the title sits there.'
    )
    is_active = models.BooleanField(default=True, verbose_name='Active')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Created')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated')

    class Meta:
        verbose_name = 'Film'
        verbose_name_plural = 'Films'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @classmethod
    def for_slideshow(cls, limit=6):
        """فیلم‌های اسلایدشو: اول آن‌هایی که تصویر دارند، بعد جدیدترین‌ها"""
        movies = list(cls.objects.filter(is_active=True).select_related('genre'))
        movies.sort(key=lambda m: not (m.backdrop or m.poster))
        return movies[:limit]

    @property
    def cover_style(self):
        """شماره طرح کاور آماده (۰ تا ۴) برای فیلم‌هایی که پوستر ندارند"""
        return (self.pk or 0) % 5

    @property
    def duration_display(self):
        """نمایش مدت زمان به فرمت ساعت و دقیقه"""
        if not self.duration:
            return '—'
        hours, minutes = divmod(self.duration, 60)
        if hours > 0 and minutes > 0:
            return f'{hours} h {minutes} min'
        elif hours > 0:
            return f'{hours} h'
        else:
            return f'{minutes} min'
