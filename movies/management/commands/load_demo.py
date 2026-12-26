"""python manage.py load_demo : شش فیلم نمونه با پوستر، سه سینما و سانس‌های یک هفته آینده را می‌سازد.
اجرای دوباره چیزی را تکراری نمی‌کند و به فیلم‌ها و سینماهای خودت دست نمی‌زند."""
from datetime import time, timedelta
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from cinemas.models import Cinema, ShowTime
from movies.models import Genre, Movie
from screenings.models import Screening

ART = Path(__file__).resolve().parents[2] / 'demo_art'

FILMS = [
    ('the-house-across', 'The House Across', 'Comedy', 100, 'Negar Saberi', 'Parisa Moini, Hamed Rahnama, Soheil Tavakol',
     'A family swaps homes to avoid their relatives. The relatives rent the house across the street.'),
    ('eleven-minutes', 'Eleven Minutes', 'Science fiction', 138, 'Arash Kian', 'Dariush Mehrabi, Roya Kamrani',
     'A watchmaker finds a device that takes back exactly eleven minutes, and nothing more.'),
    ('the-other-profile', 'The Other Profile', 'Drama', 112, 'Leila Azarmehr', 'Tara Shokouhi, Behnam Ardalan',
     'Two strangers sit for the same portrait, ten years and one sea apart.'),
    ('snowbound', 'Snowbound', 'Mystery', 125, 'Kaveh Sepehri', 'Shirin Vaziri, Omid Farhang, Mahin Dadgar',
     'The pass is closed. Eight guests wait out the storm in a teahouse, and the snow outside shows nine shadows.'),
    ('wind-in-the-alley', 'Wind in the Alley', 'Family', 95, 'Mina Rastin', 'Kian Bahari, Sara Bahari, Jalal Noori',
     'Two neighbours fall out over a kite, and the whole street has to pick a side.'),
    ('last-train-to-ahvaz', 'Last Train to Ahvaz', 'Drama', 108, 'Bahram Nikpey', 'Farid Kashani, Nasrin Oladi',
     'On his last night at work, an old signalman meets a passenger whose ticket is twenty years old.'),
]
CINEMAS = [
    ('Laleh Cinema', 'Tehran', '18 Laleh Street, by the north gate of the park', 180, 90000),
    ('Karun Picture House', 'Ahvaz', '4 Riverside Road, next to the old bridge', 120, 70000),
    ('Naghsh Cinema', 'Isfahan', '27 Chahar Bagh Avenue', 150, 80000),
]
SLOTS = [(time(15, 0), 'Matinee'), (time(18, 0), 'Evening'), (time(21, 0), 'Late show')]


class Command(BaseCommand):
    help = 'Adds six demo films with posters, three cinemas and a week of screenings.'

    @transaction.atomic
    def handle(self, *args, **options):
        films = []
        for slug, title, genre, minutes, director, cast, story in FILMS:
            movie, created = Movie.objects.get_or_create(title=title, defaults={
                'genre': Genre.objects.get_or_create(name=genre)[0], 'duration': minutes,
                'director': director, 'cast': cast, 'summary': story,
            })
            for field, kind in (('poster', 'poster'), ('backdrop', 'wide')):
                if not getattr(movie, field):
                    with open(ART / f'{slug}-{kind}.jpg', 'rb') as fh:
                        getattr(movie, field).save(f'{slug}.jpg', File(fh), save=True)
            films.append(movie)

        made, today = 0, timezone.localdate()
        for c, (name, city, address, seats, price) in enumerate(CINEMAS):
            cinema, _ = Cinema.objects.get_or_create(name=name, city=city, defaults={'address': address, 'capacity': seats})
            for t, (start, label) in enumerate(SLOTS):
                slot, _ = ShowTime.objects.get_or_create(cinema=cinema, time=start, defaults={'label': label})
                for day in range(7):
                    date = today + timedelta(days=day)
                    if Screening.objects.filter(cinema=cinema, showtime=slot, date=date).exists():
                        continue
                    try:
                        Screening.objects.create(cinema=cinema, showtime=slot, date=date, price=price,
                                                 movie=films[(day + t + c * 2) % len(films)])
                        made += 1
                    except ValidationError:
                        pass  # تداخل با برنامه‌ای که خودت ساخته‌ای
        self.stdout.write(self.style.SUCCESS(f'Demo ready: {len(films)} films, {len(CINEMAS)} cinemas, {made} new screenings.'))
