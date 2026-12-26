from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from screenings.models import Screening
from .models import Reservation
from .forms import ReservationForm
from wallet.models import Transaction
from django.db import models
from django.db.models import Q


# ═══════════════════════════════════════════════════════════════
#  🎬  مشتری — صفحه رزرو (انتخاب تعداد صندلی)
# ═══════════════════════════════════════════════════════════════

@login_required
def reservation_create(request, screening_id):
    """مرحله ۱: انتخاب تعداد صندلی"""
    screening = get_object_or_404(Screening, pk=screening_id, is_active=True)

    if request.user.role != 'customer':
        messages.error(request, 'Only customers can book seats.')
        return redirect('customer_screening_list')

    if screening.is_past:
        messages.error(request, 'This screening has already started.')
        return redirect('customer_screening_list')

    if screening.is_full:
        messages.error(request, 'This screening is sold out.')
        return redirect('customer_screening_list')

    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            seat_count = form.cleaned_data['seat_count']

            if seat_count > screening.remaining_capacity:
                messages.error(
                    request,
                    f'Not enough seats. Seats left: {screening.remaining_capacity}.'
                )
            else:
                total_price = seat_count * screening.price

                if request.user.wallet_balance < total_price:
                    messages.error(
                        request,
                        f'Your wallet is short. This booking costs {total_price:,} Toman '
                        f'and you have {request.user.wallet_balance:,} Toman.'
                    )
                else:
                    request.session['reservation_data'] = {
                        'screening_id': screening.id,
                        'seat_count': seat_count,
                        'total_price': total_price,
                    }
                    return redirect('reservation_confirm')
    else:
        form = ReservationForm()

    context = {
        'screening': screening,
        'form': form,
        'wallet_balance': request.user.wallet_balance,
    }
    return render(request, 'reservations/customer/reservation_create.html', context)


# ═══════════════════════════════════════════════════════════════
#  ✅  مشتری — صفحه تأیید نهایی رزرو
# ═══════════════════════════════════════════════════════════════

@login_required
def reservation_confirm(request):
    """مرحله ۲: تأیید نهایی و پرداخت از کیف پول"""
    reservation_data = request.session.get('reservation_data')

    if not reservation_data:
        messages.error(request, 'Choose a screening to start a booking.')
        return redirect('customer_screening_list')

    screening = get_object_or_404(Screening, pk=reservation_data['screening_id'])
    seat_count = reservation_data['seat_count']
    total_price = reservation_data['total_price']

    if request.method == 'POST':
        if seat_count > screening.remaining_capacity:
            messages.error(request, 'Those seats were just taken. Choose another screening or fewer seats.')
            del request.session['reservation_data']
            return redirect('customer_screening_list')

        if request.user.wallet_balance < total_price:
            messages.error(
                request,
                f'Your wallet is short. This booking costs {total_price:,} Toman '
                f'and you have {request.user.wallet_balance:,} Toman.'
            )
            del request.session['reservation_data']
            return redirect('customer_screening_list')

        if screening.is_past:
            messages.error(request, 'This screening has already started.')
            del request.session['reservation_data']
            return redirect('customer_screening_list')

        # ---- ثبت رزرو (کد پیگیری خودکار تولید میشه) ----
        reservation = Reservation(
            user=request.user,
            screening=screening,
            seat_count=seat_count,
            total_price=total_price,
            status=Reservation.Status.CONFIRMED,
        )
        reservation.save()

        reservation.confirm_reservation()

        # ── ثبت لاگ تراکنش خرید ──
        Transaction.log_purchase(
            user=request.user,
            amount=total_price,
            tracking_code=reservation.tracking_code,
        )

        del request.session['reservation_data']

        messages.success(
            request,
            f'Booked. Your tracking code is {reservation.tracking_code}.'
        )
        return redirect('reservation_success', reservation_id=reservation.pk)

    context = {
        'screening': screening,
        'seat_count': seat_count,
        'total_price': total_price,
        'wallet_balance': request.user.wallet_balance,
        'remaining_balance': request.user.wallet_balance - total_price,
    }
    return render(request, 'reservations/customer/reservation_confirm.html', context)


# ═══════════════════════════════════════════════════════════════
#  🎉  مشتری — صفحه موفقیت رزرو
# ═══════════════════════════════════════════════════════════════

@login_required
def reservation_success(request, reservation_id):
    """صفحه نمایش موفقیت‌آمیز بودن رزرو"""
    reservation = get_object_or_404(
        Reservation, pk=reservation_id, user=request.user
    )

    context = {
        'reservation': reservation,
    }
    return render(request, 'reservations/customer/reservation_success.html', context)


# ═══════════════════════════════════════════════════════════════
#  📋  مشتری — لیست رزروهای من
# ═══════════════════════════════════════════════════════════════

@login_required
def my_reservations(request):
    """لیست رزروهای مشتری — با پشتیبانی از اکران‌های حذف شده"""
    reservations = Reservation.objects.filter(
        user=request.user
    ).select_related(
        'screening', 'screening__movie', 'screening__cinema', 'screening__showtime'
    ).order_by('-created_at')

    reservation_list = []
    for res in reservations:
        # ─── تعیین اطلاعات نمایشی ───
        if res.screening:
            date_obj = res.screening.date
            start_time = res.screening.start_time
            movie_title = res.screening.movie.title
            cinema_name = res.screening.cinema.name
        elif res.snapshot_date:
            date_obj = res.snapshot_date
            start_time = res.snapshot_start_time
            movie_title = res.snapshot_movie_title or '(deleted)'
            cinema_name = res.snapshot_cinema_name or '(deleted)'
        else:
            date_obj = res.created_at.date()
            start_time = None
            movie_title = '(not available)'
            cinema_name = '(not available)'

        reservation_list.append({
            'reservation': res,
            'show_date': date_obj,
            'start_time': start_time,
            'movie_title': movie_title,
            'cinema_name': cinema_name,
            'screening_deleted': res.screening is None,
        })

    context = {
        'reservation_list': reservation_list,
    }
    return render(request, 'reservations/customer/reservation_list.html', context)


# ═══════════════════════════════════════════════════════════════
#  ❌  مشتری — لغو رزرو
# ═══════════════════════════════════════════════════════════════

@login_required
def reservation_cancel(request, reservation_id):
    """لغو رزرو توسط مشتری"""
    reservation = get_object_or_404(
        Reservation, pk=reservation_id, user=request.user
    )

    # بررسی وضعیت‌های لغو شده
    if reservation.status in [Reservation.Status.CANCELLED, Reservation.Status.CANCELLED_BY_ADMIN]:
        messages.warning(request, 'This booking is already cancelled.')
        return redirect('my_reservations')

    # بررسی وجود اکران
    if not reservation.screening:
        messages.error(request, 'The cinema deleted this screening.')
        return redirect('my_reservations')

    if reservation.screening.is_past:
        messages.error(request, 'This screening has already started, so it cannot be cancelled.')
        return redirect('my_reservations')

    if request.method == 'POST':
        try:
            reservation.cancel_reservation(reason='Cancelled by the customer')

            # ── ثبت لاگ تراکنش بازگشت وجه مشتری ──
            Transaction.log_refund_customer(
                user=reservation.user,  # نه request.user که موجودی قبل از لغو را دارد
                amount=reservation.total_price,
                tracking_code=reservation.tracking_code,
            )

            messages.success(
                request,
                f'Booking {reservation.tracking_code} cancelled. '
                f'{reservation.total_price:,} Toman is back in your wallet.'
            )
        except ValidationError as e:
            messages.error(request, str(e))

        return redirect('my_reservations')

    messages.warning(request, 'Use the Cancel booking button on the ticket.')
    return redirect('my_reservations')


# ═══════════════════════════════════════════════════════════════
#  🔍  عمومی — استعلام رزرو با کد پیگیری (بدون نیاز به لاگین)
# ═══════════════════════════════════════════════════════════════

def reservation_track(request):
    """استعلام وضعیت رزرو با کد پیگیری — بدون نیاز به لاگین"""
    reservation = None
    searched = False

    if request.method == 'POST':
        tracking_code = request.POST.get('tracking_code', '').strip().upper()
        searched = True

        if tracking_code:
            try:
                reservation = Reservation.objects.select_related(
                    'screening', 'screening__movie', 'screening__cinema'
                ).get(tracking_code=tracking_code)

            except Reservation.DoesNotExist:
                messages.error(request, 'No booking has that tracking code. Check it and try again.')
        else:
            messages.error(request, 'Enter a tracking code.')

    context = {
        'reservation': reservation,
        'searched': searched,
    }
    return render(request, 'reservations/customer/reservation_track.html', context)


# ═══════════════════════════════════════════════════════════════
#  📊  ادمین — لیست همه رزروها
# ═══════════════════════════════════════════════════════════════

@login_required
def admin_reservation_list(request):
    """لیست رزروها — پنل ادمین"""
    if request.user.role != 'admin':
        return redirect('customer_home')

    reservations = Reservation.objects.select_related(
        'user', 'screening', 'screening__movie', 'screening__cinema'
    ).order_by('-created_at')

    # ── جستجوی عمومی ──
    search_query = request.GET.get('search', '').strip()
    if search_query:
        reservations = reservations.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__phone_number__icontains=search_query) |
            Q(screening__movie__title__icontains=search_query) |
            Q(tracking_code__icontains=search_query)
        )

    # ── جستجوی کد پیگیری ──
    tracking_query = request.GET.get('tracking', '').strip().upper()
    if tracking_query:
        reservations = reservations.filter(tracking_code__icontains=tracking_query)

    # ── فیلتر وضعیت ──
    status_filter = request.GET.get('status', '').strip()
    if status_filter in ('confirmed', 'cancelled', 'cancelled_admin'):
        reservations = reservations.filter(status=status_filter)

    # ── تبدیل تاریخ به شمسی — با پشتیبانی از اکران حذف شده ──
    reservation_list = []
    for res in reservations:
        if res.screening:
            date_obj = res.screening.date
            movie_title = res.screening.movie.title
            cinema_name = res.screening.cinema.name
        elif res.snapshot_date:
            date_obj = res.snapshot_date
            movie_title = res.snapshot_movie_title or '(deleted)'
            cinema_name = res.snapshot_cinema_name or '(deleted)'
        else:
            date_obj = res.created_at.date()
            movie_title = '(not available)'
            cinema_name = '(not available)'

        reservation_list.append({
            'reservation': res,
            'show_date': date_obj,
            'movie_title': movie_title,
            'cinema_name': cinema_name,
        })

    context = {
        'reservation_list': reservation_list,
        'search_query': search_query,
        'tracking_query': tracking_query,
        'status_filter': status_filter,
    }
    return render(request, 'reservations/admin/reservation_list.html', context)
