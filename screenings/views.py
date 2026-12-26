from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.http import JsonResponse
from .models import Screening
from .forms import ScreeningForm, ScreeningSearchForm
from cinemas.models import Cinema, ShowTime
from wallet.models import Transaction
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_date


# ========================
#     API Endpoints
# ========================

@login_required
def api_cinema_showtimes(request, cinema_id):
    """API: دریافت سانس‌های فعال یک سینما (برای AJAX)"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Admins only'}, status=403)

    showtimes = ShowTime.objects.filter(
        cinema_id=cinema_id,
        is_active=True
    ).order_by('time')

    data = []
    for st in showtimes:
        label = st.label if st.label else ''
        time_str = st.time.strftime('%H:%M')
        display = f"{time_str}"
        if label:
            display = f"{time_str} ({label})"
        data.append({
            'id': st.id,
            'time': time_str,
            'label': label,
            'display': display,
        })

    return JsonResponse({'showtimes': data})


@login_required
def api_movie_duration(request, movie_id):
    """API: دریافت مدت زمان یک فیلم (برای AJAX)"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Admins only'}, status=403)

    from movies.models import Movie
    try:
        movie = Movie.objects.get(pk=movie_id)
        return JsonResponse({
            'duration': movie.duration,
            'duration_display': movie.duration_display,
        })
    except Movie.DoesNotExist:
        return JsonResponse({'error': 'Film not found'}, status=404)


# ========================
#     ویوهای ادمین
# ========================

@login_required
def admin_screening_list(request):
    """لیست برنامه‌های اکران - پنل ادمین"""
    if not request.user.is_staff:
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    screenings = Screening.objects.select_related('movie', 'cinema', 'showtime').all()

    # جستجو
    search = request.GET.get('search', '')
    if search:
        screenings = screenings.filter(
            Q(movie__title__icontains=search) |
            Q(cinema__name__icontains=search)
        )

    # فیلتر سینما
    cinema_id = request.GET.get('cinema', '')
    if cinema_id:
        screenings = screenings.filter(cinema_id=cinema_id)

    # فیلتر تاریخ
    date_str = request.GET.get('date', '')
    if date_str:
        try:
            show_date = parse_date(date_str)
        except ValueError:
            show_date = None
        if show_date:
            screenings = screenings.filter(date=show_date)

    cinemas = Cinema.objects.filter(is_active=True)

    context = {
        'screenings': screenings,
        'cinemas': cinemas,
        'search': search,
        'selected_cinema': cinema_id,
        'selected_date': date_str,
    }
    return render(request, 'screenings/admin/screening_list.html', context)


@login_required
def admin_screening_create(request):
    """ایجاد برنامه اکران جدید"""
    if not request.user.is_staff:
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    if request.method == 'POST':
        form = ScreeningForm(request.POST)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'Screening added.')
                return redirect('admin_screening_list')
            except ValidationError as e:
                if hasattr(e, 'message_dict'):
                    for field, errors in e.message_dict.items():
                        for error in errors:
                            if field == '__all__':
                                form.add_error(None, error)
                            else:
                                form.add_error(field, error)
                elif hasattr(e, 'messages'):
                    for error in e.messages:
                        form.add_error(None, error)
                else:
                    form.add_error(None, str(e))
            except Exception as e:
                form.add_error(None, f'The screening was not saved: {str(e)}')
    else:
        form = ScreeningForm()

    context = {
        'form': form,
        'title': 'Add a screening',
        'button_text': 'Add screening',
    }
    return render(request, 'screenings/admin/screening_form.html', context)


@login_required
def admin_screening_edit(request, pk):
    """ویرایش برنامه اکران"""
    if not request.user.is_staff:
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    screening = get_object_or_404(Screening, pk=pk)

    if request.method == 'POST':
        form = ScreeningForm(request.POST, instance=screening)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'Screening saved.')
                return redirect('admin_screening_list')
            except ValidationError as e:
                if hasattr(e, 'message_dict'):
                    for field, errors in e.message_dict.items():
                        for error in errors:
                            if field == '__all__':
                                form.add_error(None, error)
                            else:
                                form.add_error(field, error)
                elif hasattr(e, 'messages'):
                    for error in e.messages:
                        form.add_error(None, error)
                else:
                    form.add_error(None, str(e))
            except Exception as e:
                form.add_error(None, f'The screening was not saved: {str(e)}')
    else:
        form = ScreeningForm(instance=screening)

    context = {
        'form': form,
        'screening': screening,
        'title': f'Edit screening of {screening.movie.title}',
        'button_text': 'Save changes',
    }
    return render(request, 'screenings/admin/screening_form.html', context)


@login_required
def admin_screening_delete(request, pk):
    """حذف برنامه اکران + لغو خودکار رزروها و برگشت پول"""
    if not request.user.is_staff:
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    screening = get_object_or_404(Screening, pk=pk)

    if request.method == 'POST':
        movie_title = screening.movie.title
        cinema_name = screening.cinema.name
        screening_date = screening.date

        # پیدا کردن رزروهای فعال این اکران
        from reservations.models import Reservation
        active_reservations = Reservation.objects.filter(
            screening=screening,
            status=Reservation.Status.CONFIRMED
        )

        cancelled_count = 0
        total_refunded = 0

        # لغو هر رزرو و برگشت پول
        for reservation in active_reservations:
            if reservation.cancel_by_admin(reason=f'The cinema withdrew this screening of {movie_title}'):
                cancelled_count += 1
                total_refunded += reservation.total_price

                # ── ثبت لاگ تراکنش بازگشت وجه ادمین ──
                Transaction.log_refund_admin(
                    user=reservation.user,
                    amount=reservation.total_price,
                    tracking_code=reservation.tracking_code,
                )

        # حالا اکران رو حذف کن
        screening.delete()

        # پیام موفقیت
        if cancelled_count > 0:
            messages.success(
                request,
                f'Screening of “{movie_title}” deleted. Bookings cancelled: {cancelled_count}. '
                f'{total_refunded:,} Toman went back to customer wallets.'
            )
        else:
            messages.success(request, f'Screening of “{movie_title}” deleted.')

        return redirect('admin_screening_list')

    # نمایش تعداد رزروهای فعال در صفحه تأیید
    from reservations.models import Reservation
    active_reservations_count = Reservation.objects.filter(
        screening=screening,
        status=Reservation.Status.CONFIRMED
    ).count()

    total_refund_amount = Reservation.objects.filter(
        screening=screening,
        status=Reservation.Status.CONFIRMED
    ).aggregate(total=Sum('total_price'))['total'] or 0

    context = {
        'screening': screening,
        'active_reservations_count': active_reservations_count,
        'total_refund_amount': total_refund_amount,
    }
    return render(request, 'screenings/admin/screening_confirm_delete.html', context)


# ========================
#     ویوهای مشتری
# ========================

@login_required
def customer_screening_list(request):
    """لیست برنامه‌های اکران برای مشتری"""
    screenings = Screening.objects.select_related(
        'movie', 'cinema', 'showtime'
    ).filter(is_active=True)

    # جستجو
    search = request.GET.get('search', '')
    if search:
        screenings = screenings.filter(
            Q(movie__title__icontains=search) |
            Q(cinema__name__icontains=search)
        )

    # فیلتر سینما
    cinema_id = request.GET.get('cinema', '')
    if cinema_id:
        screenings = screenings.filter(cinema_id=cinema_id)

    # فیلتر تاریخ
    date_str = request.GET.get('date', '')
    if date_str:
        try:
            show_date = parse_date(date_str)
        except ValueError:
            show_date = None
        if show_date:
            screenings = screenings.filter(date=show_date)

    cinemas = Cinema.objects.filter(is_active=True)

    # سانس‌های پیش رو جدا از سانس‌های گذشته
    screenings = list(screenings)
    upcoming = [s for s in screenings if not s.is_past]
    past = [s for s in reversed(screenings) if s.is_past]

    context = {
        'upcoming': upcoming,
        'past': past,
        'cinemas': cinemas,
        'search': search,
        'selected_cinema': cinema_id,
        'selected_date': date_str,
    }
    return render(request, 'screenings/customer/screening_list.html', context)


@login_required
def customer_screening_detail(request, pk):
    """جزئیات یک برنامه اکران برای مشتری"""
    screening = get_object_or_404(
        Screening.objects.select_related('movie', 'cinema', 'showtime'),
        pk=pk,
        is_active=True
    )

    context = {
        'screening': screening,
    }
    return render(request, 'screenings/customer/screening_detail.html', context)
