from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q
from .models import Cinema, ShowTime
from .forms import CinemaForm, ShowTimeFormSet
from wallet.models import Transaction


def is_admin(user):
    return user.is_staff or user.is_superuser


# ============================================================
#                    بخش مشتریان
# ============================================================

def customer_cinema_list(request):
    query = request.GET.get('q', '')
    cinemas = Cinema.objects.filter(
        is_active=True
    ).prefetch_related('showtimes')

    if query:
        cinemas = cinemas.filter(
            Q(name__icontains=query) |
            Q(city__icontains=query) |
            Q(address__icontains=query)
        )
    cinemas = cinemas.order_by('-created_at')
    return render(request, 'cinemas/customer/cinema_list.html', {
        'cinemas': cinemas,
        'query': query,
    })


def customer_cinema_detail(request, pk):
    cinema = get_object_or_404(Cinema, pk=pk, is_active=True)
    showtimes = cinema.showtimes.filter(is_active=True).order_by('time')
    screenings = cinema.screenings.filter(is_active=True).select_related(
        'movie', 'showtime'
    ).order_by('date', 'showtime__time')
    return render(request, 'cinemas/customer/cinema_detail.html', {
        'cinema': cinema,
        'showtimes': showtimes,
        'screenings': [s for s in screenings if not s.is_past],
    })


# ============================================================
#                    بخش ادمین
# ============================================================

@login_required
@user_passes_test(is_admin)
def admin_cinema_list(request):
    cinemas = Cinema.objects.prefetch_related(
        'showtimes'
    ).all().order_by('-created_at')
    return render(request, 'cinemas/admin/cinema_list.html', {
        'cinemas': cinemas,
    })


def _count_active_showtimes(formset):
    """شمارش سانس‌های فعال: غیرحذف‌شده + دارای time + تیک is_active"""
    count = 0
    for form in formset:
        if not hasattr(form, 'cleaned_data') or not form.cleaned_data:
            continue
        if form.cleaned_data.get('DELETE', False):
            continue
        if not form.cleaned_data.get('time'):
            continue
        if form.cleaned_data.get('is_active', True):
            count += 1
    return count


@login_required
@user_passes_test(is_admin)
def admin_cinema_create(request):
    if request.method == 'POST':
        form = CinemaForm(request.POST, request.FILES)
        formset = ShowTimeFormSet(request.POST, prefix='showtimes')

        if form.is_valid() and formset.is_valid():
            active_count = _count_active_showtimes(formset)

            if active_count == 0:
                if request.POST.get('confirm_deactivate') == 'yes':
                    cinema = form.save(commit=False)
                    cinema.is_active = False
                    cinema.save()
                    formset.instance = cinema
                    formset.save()
                    messages.warning(
                        request,
                        f'“{cinema.name}” was created with no active time slots, so it is saved as inactive.'
                    )
                    return redirect('admin_cinema_list')
                else:
                    return render(request, 'cinemas/admin/cinema_form.html', {
                        'form': form,
                        'formset': formset,
                        'title': 'Add a cinema',
                        'button_text': 'Add cinema',
                        'is_edit': False,
                        'show_deactivate_warning': True,
                        'warning_message': 'This cinema has no active time slots.',
                        'cinema_name': form.cleaned_data.get('name', 'This cinema'),
                    })

            cinema = form.save()
            formset.instance = cinema
            formset.save()
            messages.success(request, f'“{cinema.name}” added.')
            return redirect('admin_cinema_list')
    else:
        form = CinemaForm()
        formset = ShowTimeFormSet(prefix='showtimes')

    return render(request, 'cinemas/admin/cinema_form.html', {
        'form': form,
        'formset': formset,
        'title': 'Add a cinema',
        'button_text': 'Add cinema',
        'is_edit': False,
    })


@login_required
@user_passes_test(is_admin)
def admin_cinema_edit(request, pk):
    cinema = get_object_or_404(Cinema, pk=pk)

    if request.method == 'POST':
        form = CinemaForm(request.POST, request.FILES, instance=cinema)
        formset = ShowTimeFormSet(request.POST, prefix='showtimes', instance=cinema)

        if form.is_valid() and formset.is_valid():
            active_count = _count_active_showtimes(formset)

            if active_count == 0:
                if request.POST.get('confirm_deactivate') == 'yes':
                    cinema = form.save(commit=False)
                    cinema.is_active = False
                    cinema.save()
                    formset.save()
                    messages.warning(
                        request,
                        f'“{cinema.name}” has no active time slots, so it is now inactive.'
                    )
                    return redirect('admin_cinema_list')
                else:
                    return render(request, 'cinemas/admin/cinema_form.html', {
                        'form': form,
                        'formset': formset,
                        'title': f'Edit {cinema.name}',
                        'button_text': 'Save changes',
                        'is_edit': True,
                        'cinema': cinema,
                        'show_deactivate_warning': True,
                        'warning_message': 'Every time slot of this cinema is removed or switched off.',
                    })

            cinema = form.save()
            formset.save()
            messages.success(request, f'“{cinema.name}” saved.')
            return redirect('admin_cinema_list')
    else:
        form = CinemaForm(instance=cinema)
        formset = ShowTimeFormSet(prefix='showtimes', instance=cinema)

    return render(request, 'cinemas/admin/cinema_form.html', {
        'form': form,
        'formset': formset,
        'title': f'Edit {cinema.name}',
        'button_text': 'Save changes',
        'is_edit': True,
        'cinema': cinema,
    })


@login_required
@user_passes_test(is_admin)
def admin_cinema_delete(request, pk):
    cinema = get_object_or_404(Cinema, pk=pk)

    # ── آمار رزروهای فعال این سینما (برای نمایش در صفحه تأیید) ──
    from screenings.models import Screening
    from reservations.models import Reservation
    from django.db.models import Sum

    active_screenings = Screening.objects.filter(cinema=cinema, is_active=True)
    active_reservations = Reservation.objects.filter(
        screening__in=active_screenings,
        status='confirmed'
    )
    reservation_count = active_reservations.count()
    total_refund = active_reservations.aggregate(
        total=Sum('total_price')
    )['total'] or 0

    if request.method == 'POST':
        name = cinema.name

        # ─── مرحله ۱: لغو تمام رزروهای فعال مرتبط با اکران‌های این سینما ───
        confirmed_reservations = Reservation.objects.filter(
            screening__cinema=cinema,
            status='confirmed'
        ).select_related('user', 'screening')

        cancelled_count = 0
        refunded_amount = 0

        for reservation in confirmed_reservations:
            # اسنپ‌شات ذخیره کن (اگه قبلاً نشده)
            if not reservation.snapshot_movie_title and reservation.screening:
                reservation.snapshot_movie_title = reservation.screening.movie.title
                reservation.snapshot_cinema_name = reservation.screening.cinema.name
                reservation.snapshot_date = reservation.screening.date
                reservation.snapshot_start_time = reservation.screening.showtime.time
                reservation.save(update_fields=[
                    'snapshot_movie_title', 'snapshot_cinema_name',
                    'snapshot_date', 'snapshot_start_time'
                ])

            # لغو توسط ادمین (برگشت پول + تغییر وضعیت)
            result = reservation.cancel_by_admin(
                reason=f'{name} was closed'
            )
            if result:
                cancelled_count += 1
                refunded_amount += reservation.total_price

                # ── ثبت لاگ تراکنش بازگشت وجه ادمین ──
                Transaction.log_refund_admin(
                    user=reservation.user,
                    amount=reservation.total_price,
                    tracking_code=reservation.tracking_code,
                )

        # ─── مرحله ۲: غیرفعال کردن تمام اکران‌های این سینما ───
        all_screenings = Screening.objects.filter(cinema=cinema)
        deactivated_count = all_screenings.filter(is_active=True).update(is_active=False)

        # ─── مرحله ۳: حذف سینما ───
        cinema.delete()

        # ─── پیام نهایی ───
        msg = f'“{name}” deleted.'
        if deactivated_count:
            msg += f' Screenings switched off: {deactivated_count}.'
        if cancelled_count:
            msg += f' Bookings cancelled: {cancelled_count}. {refunded_amount:,} Toman went back to customer wallets.'

        messages.success(request, msg)
        return redirect('admin_cinema_list')

    return render(request, 'cinemas/admin/cinema_confirm_delete.html', {
        'cinema': cinema,
        'reservation_count': reservation_count,
        'total_refund': total_refund,
        'active_screening_count': active_screenings.count(),
    })


@login_required
@user_passes_test(is_admin)
def admin_cinema_toggle(request, pk):
    cinema = get_object_or_404(Cinema, pk=pk)
    if request.method == 'POST':
        if not cinema.is_active:
            active_showtimes = cinema.showtimes.filter(is_active=True).count()
            if active_showtimes == 0:
                messages.error(
                    request,
                    f'“{cinema.name}” has no active time slots. Add one first.'
                )
                return redirect('admin_cinema_list')
        cinema.is_active = not cinema.is_active
        cinema.save()
        status = 'active' if cinema.is_active else 'inactive'
        messages.success(request, f'“{cinema.name}” is now {status}.')
    return redirect('admin_cinema_list')
