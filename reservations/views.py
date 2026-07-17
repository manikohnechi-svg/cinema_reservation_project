from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from screenings.models import Screening
from .models import Reservation
from .forms import ReservationForm
from wallet.models import Transaction
import jdatetime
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
        messages.error(request, 'فقط مشتریان می‌توانند رزرو کنند.')
        return redirect('customer_screening_list')

    if screening.is_past:
        messages.error(request, 'این سانس گذشته است و امکان رزرو ندارد.')
        return redirect('customer_screening_list')

    if screening.is_full:
        messages.error(request, 'ظرفیت این سانس تکمیل شده است.')
        return redirect('customer_screening_list')

    jalali_date = jdatetime.date.fromgregorian(date=screening.date).strftime('%Y/%m/%d')

    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            seat_count = form.cleaned_data['seat_count']

            if seat_count > screening.remaining_capacity:
                messages.error(
                    request,
                    f'ظرفیت کافی نیست. فقط {screening.remaining_capacity} صندلی باقی مانده.'
                )
            else:
                total_price = seat_count * screening.price

                if request.user.wallet_balance < total_price:
                    messages.error(
                        request,
                        f'موجودی کیف پول کافی نیست! '
                        f'مبلغ مورد نیاز: {total_price:,} تومان | '
                        f'موجودی شما: {request.user.wallet_balance:,} تومان'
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
        'jalali_date': jalali_date,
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
        messages.error(request, 'اطلاعات رزرو یافت نشد. لطفاً دوباره تلاش کنید.')
        return redirect('customer_screening_list')

    screening = get_object_or_404(Screening, pk=reservation_data['screening_id'])
    seat_count = reservation_data['seat_count']
    total_price = reservation_data['total_price']

    jalali_date = jdatetime.date.fromgregorian(date=screening.date).strftime('%Y/%m/%d')

    if request.method == 'POST':
        if seat_count > screening.remaining_capacity:
            messages.error(request, 'متأسفانه ظرفیت کافی نیست. لطفاً دوباره تلاش کنید.')
            del request.session['reservation_data']
            return redirect('customer_screening_list')

        if request.user.wallet_balance < total_price:
            messages.error(
                request,
                f'موجودی کیف پول کافی نیست! '
                f'مبلغ: {total_price:,} تومان | موجودی: {request.user.wallet_balance:,} تومان'
            )
            del request.session['reservation_data']
            return redirect('customer_screening_list')

        if screening.is_past:
            messages.error(request, 'این سانس گذشته است.')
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
            f'رزرو با موفقیت ثبت شد! کد پیگیری: {reservation.tracking_code}'
        )
        return redirect('reservation_success', reservation_id=reservation.pk)

    context = {
        'screening': screening,
        'seat_count': seat_count,
        'total_price': total_price,
        'jalali_date': jalali_date,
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

    jalali_date = jdatetime.date.fromgregorian(
        date=reservation.screening.date
    ).strftime('%Y/%m/%d')

    context = {
        'reservation': reservation,
        'jalali_date': jalali_date,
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
            start_time = res.snapshot_start_time or '—'
            movie_title = res.snapshot_movie_title or '(حذف شده)'
            cinema_name = res.snapshot_cinema_name or '(حذف شده)'
        else:
            date_obj = res.created_at.date()
            start_time = '—'
            movie_title = '(اطلاعات در دسترس نیست)'
            cinema_name = '(اطلاعات در دسترس نیست)'

        # ─── تبدیل تاریخ به شمسی ───
        try:
            jalali_date = jdatetime.date.fromgregorian(date=date_obj).strftime('%Y/%m/%d')
        except Exception:
            jalali_date = str(date_obj)

        reservation_list.append({
            'reservation': res,
            'jalali_date': jalali_date,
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
        messages.warning(request, 'این رزرو قبلاً لغو شده است.')
        return redirect('my_reservations')

    # بررسی وجود اکران
    if not reservation.screening:
        messages.error(request, 'برنامه اکران این رزرو حذف شده است.')
        return redirect('my_reservations')

    if reservation.screening.is_past:
        messages.error(request, 'امکان لغو رزرو برای سانس‌های گذشته وجود ندارد.')
        return redirect('my_reservations')

    if request.method == 'POST':
        try:
            reservation.cancel_reservation(reason='لغو توسط کاربر')

            # ── ثبت لاگ تراکنش بازگشت وجه مشتری ──
            Transaction.log_refund_customer(
                user=request.user,
                amount=reservation.total_price,
                tracking_code=reservation.tracking_code,
            )

            messages.success(
                request,
                f'رزرو با کد پیگیری {reservation.tracking_code} با موفقیت لغو شد. '
                f'مبلغ {reservation.total_price:,} تومان به کیف پول شما برگشت.'
            )
        except ValidationError as e:
            messages.error(request, str(e))

        return redirect('my_reservations')

    messages.warning(request, 'برای لغو از دکمه لغو استفاده کنید.')
    return redirect('my_reservations')


# ═══════════════════════════════════════════════════════════════
#  🔍  عمومی — استعلام رزرو با کد پیگیری (بدون نیاز به لاگین)
# ═══════════════════════════════════════════════════════════════

def reservation_track(request):
    """استعلام وضعیت رزرو با کد پیگیری — بدون نیاز به لاگین"""
    reservation = None
    jalali_date = None
    searched = False

    if request.method == 'POST':
        tracking_code = request.POST.get('tracking_code', '').strip().upper()
        searched = True

        if tracking_code:
            try:
                reservation = Reservation.objects.select_related(
                    'screening', 'screening__movie', 'screening__cinema'
                ).get(tracking_code=tracking_code)

                # ─── تاریخ شمسی — با پشتیبانی از اکران حذف شده ───
                if reservation.screening:
                    date_obj = reservation.screening.date
                elif reservation.snapshot_date:
                    date_obj = reservation.snapshot_date
                else:
                    date_obj = reservation.created_at.date()

                jalali_date = jdatetime.date.fromgregorian(
                    date=date_obj
                ).strftime('%Y/%m/%d')

            except Reservation.DoesNotExist:
                messages.error(request, 'رزروی با این کد پیگیری یافت نشد.')
        else:
            messages.error(request, 'لطفاً کد پیگیری را وارد کنید.')

    context = {
        'reservation': reservation,
        'jalali_date': jalali_date,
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
        return redirect('home')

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
            movie_title = res.snapshot_movie_title or '(حذف شده)'
            cinema_name = res.snapshot_cinema_name or '(حذف شده)'
        else:
            date_obj = res.created_at.date()
            movie_title = '(اطلاعات در دسترس نیست)'
            cinema_name = '(اطلاعات در دسترس نیست)'

        try:
            jalali_date = jdatetime.date.fromgregorian(date=date_obj).strftime('%Y/%m/%d')
        except Exception:
            jalali_date = str(date_obj)

        reservation_list.append({
            'reservation': res,
            'jalali_date': jalali_date,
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
