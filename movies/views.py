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
        messages.error(request, 'شما اجازه دسترسی به این صفحه را ندارید.')
        return redirect('customer_home')

    query = request.GET.get('q', '').strip()
    movies = Movie.objects.filter(is_active=True)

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
        messages.error(request, 'شما اجازه دسترسی به این صفحه را ندارید.')
        return redirect('customer_home')

    if request.method == 'POST':
        form = MovieForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'فیلم با موفقیت ایجاد شد.')
            return redirect('admin_movie_list')
    else:
        form = MovieForm()

    context = {'form': form, 'page_title': 'افزودن فیلم جدید'}
    return render(request, 'movies/admin/movie_form.html', context)


@login_required(login_url='start_page')
def admin_movie_edit(request, pk):
    """ویرایش فیلم (فقط فیلم‌های فعال)"""
    if not is_admin(request.user):
        messages.error(request, 'شما اجازه دسترسی به این صفحه را ندارید.')
        return redirect('customer_home')

    movie = get_object_or_404(Movie, pk=pk, is_active=True)

    if request.method == 'POST':
        form = MovieForm(request.POST, instance=movie)
        if form.is_valid():
            form.save()
            messages.success(request, f'فیلم «{movie.title}» با موفقیت ویرایش شد.')
            return redirect('admin_movie_list')
    else:
        form = MovieForm(instance=movie)

    context = {'form': form, 'movie': movie, 'page_title': f'ویرایش فیلم: {movie.title}'}
    return render(request, 'movies/admin/movie_form.html', context)


@login_required(login_url='start_page')
def admin_movie_delete(request, pk):
    """حذف نرم فیلم — فقط is_active=False میشه، اکران و رزرو دست نمیخوره"""
    if not is_admin(request.user):
        messages.error(request, 'شما اجازه دسترسی به این صفحه را ندارید.')
        return redirect('customer_home')

    movie = get_object_or_404(Movie, pk=pk, is_active=True)

    if request.method == 'POST':
        movie.is_active = False
        movie.save(update_fields=['is_active'])
        messages.success(request, f'فیلم «{movie.title}» با موفقیت حذف شد. برنامه‌های اکران و رزروهای مرتبط بدون تغییر باقی ماندند.')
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
    movies = Movie.objects.filter(is_active=True)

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
    }
    return render(request, 'movies/customer/movie_list.html', context)


@login_required(login_url='start_page')
def customer_movie_detail(request, pk):
    """جزئیات فیلم برای مشتری + نمایش برنامه‌های اکران (فقط فیلم‌های فعال)"""
    import jdatetime
    from django.utils import timezone

    movie = get_object_or_404(Movie, pk=pk, is_active=True)

    # واکشی سانس‌های فعال و آینده این فیلم
    today = timezone.now().date()
    screenings = movie.screenings.filter(
        is_active=True,
        date__gte=today
    ).select_related('cinema', 'showtime').order_by('date', 'showtime__time')

    # تبدیل تاریخ‌ها به شمسی
    screening_list = []
    for s in screenings:
        jalali_date = jdatetime.date.fromgregorian(date=s.date).strftime('%Y/%m/%d')
        jalali_weekday = jdatetime.date.fromgregorian(date=s.date).strftime('%A')

        # محاسبه ساعت شروع و پایان از پراپرتی‌ها
        start = s.start_time  # پراپرتی: showtime.time
        end = s.end_time      # پراپرتی: showtime.time + movie.duration

        screening_list.append({
            'screening': s,
            'jalali_date': jalali_date,
            'jalali_weekday': jalali_weekday,
            'start_time': start,
            'end_time': end,
        })

    context = {
        'movie': movie,
        'screening_list': screening_list,
    }
    return render(request, 'movies/customer/movie_detail.html', context)
