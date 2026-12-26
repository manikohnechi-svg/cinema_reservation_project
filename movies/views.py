from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import Movie, Genre
from .forms import MovieForm, MovieSearchForm


# ──────────────────────────────────────
#  توابع کمکی
# ──────────────────────────────────────

def is_admin(user):
    return user.is_authenticated and getattr(user, 'role', None) == 'admin'


# ══════════════════════════════════════
#  ویوهای ادمین
# ══════════════════════════════════════

@login_required(login_url='start_page')
def admin_movie_list(request):
    """لیست فیلم‌ها برای ادمین + جستجو بر اساس عنوان (فقط فیلم‌های فعال)"""
    if not is_admin(request.user):
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    query = request.GET.get('q', '').strip()
    movies = Movie.objects.filter(is_active=True).select_related('genre')

    if query:
        movies = movies.filter(title__icontains=query)

    context = {
        'movies': movies,
        'search_query': query,
    }
    return render(request, 'movies/admin/movie_list.html', context)


@login_required(login_url='start_page')
def admin_movie_create(request):
    """ایجاد فیلم جدید"""
    if not is_admin(request.user):
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    if request.method == 'POST':
        form = MovieForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Film added.')
            return redirect('admin_movie_list')
    else:
        form = MovieForm()

    context = {'form': form, 'page_title': 'Add a film'}
    return render(request, 'movies/admin/movie_form.html', context)


@login_required(login_url='start_page')
def admin_movie_edit(request, pk):
    """ویرایش فیلم (فقط فیلم‌های فعال)"""
    if not is_admin(request.user):
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    movie = get_object_or_404(Movie, pk=pk, is_active=True)

    if request.method == 'POST':
        form = MovieForm(request.POST, request.FILES, instance=movie)
        if form.is_valid():
            form.save()
            messages.success(request, f'“{movie.title}” saved.')
            return redirect('admin_movie_list')
    else:
        form = MovieForm(instance=movie)

    context = {'form': form, 'movie': movie, 'page_title': f'Edit {movie.title}'}
    return render(request, 'movies/admin/movie_form.html', context)


@login_required(login_url='start_page')
def admin_movie_delete(request, pk):
    """حذف نرم فیلم — فقط is_active=False میشه، اکران و رزرو دست نمیخوره"""
    if not is_admin(request.user):
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    movie = get_object_or_404(Movie, pk=pk, is_active=True)

    if request.method == 'POST':
        movie.is_active = False
        movie.save(update_fields=['is_active'])
        messages.success(request, f'“{movie.title}” removed from the film list. Its screenings and bookings stay as they are.')
        return redirect('admin_movie_list')

    # آمار اکران‌ها و رزروهای فعال این فیلم (فقط برای نمایش اطلاعاتی)
    from screenings.models import Screening
    from reservations.models import Reservation

    active_screenings = Screening.objects.filter(movie=movie, is_active=True)
    active_reservations = Reservation.objects.filter(
        screening__in=active_screenings,
        status='confirmed'
    )

    context = {
        'movie': movie,
        'active_screening_count': active_screenings.count(),
        'active_reservation_count': active_reservations.count(),
    }
    return render(request, 'movies/admin/movie_confirm_delete.html', context)


# ══════════════════════════════════════
#  ویوهای مشتری
# ══════════════════════════════════════

@login_required(login_url='start_page')
def customer_movie_list(request):
    """لیست فیلم‌ها برای مشتری + جستجو بر اساس عنوان + فیلتر ژانر (فقط فیلم‌های فعال)"""
    query = request.GET.get('q', '').strip()
    genre_id = request.GET.get('genre', '').strip()
    movies = Movie.objects.filter(is_active=True).select_related('genre')

    # فیلتر جستجوی متنی
    if query:
        movies = movies.filter(title__icontains=query)

    # فیلتر ژانر
    if genre_id:
        movies = movies.filter(genre_id=genre_id)

    # لیست تمام ژانرها برای دراپ‌داون
    genres = Genre.objects.all()

    context = {
        'movies': movies,
        'search_query': query,
        'genres': genres,
        'selected_genre': genre_id,
        # اسلایدشو فقط وقتی فیلتری فعال نیست
        'slides': [] if (query or genre_id) else Movie.for_slideshow(),
    }
    return render(request, 'movies/customer/movie_list.html', context)


@login_required(login_url='start_page')
def customer_movie_detail(request, pk):
    """جزئیات فیلم برای مشتری + نمایش برنامه‌های اکران (فقط فیلم‌های فعال)"""
    from django.utils import timezone

    movie = get_object_or_404(Movie, pk=pk, is_active=True)

    # واکشی سانس‌های فعال و آینده این فیلم
    today = timezone.now().date()
    screenings = movie.screenings.filter(
        is_active=True,
        date__gte=today
    ).select_related('cinema', 'showtime').order_by('date', 'showtime__time')

    screening_list = [s for s in screenings if not s.is_past]

    context = {
        'movie': movie,
        'screening_list': screening_list,
    }
    return render(request, 'movies/customer/movie_detail.html', context)
