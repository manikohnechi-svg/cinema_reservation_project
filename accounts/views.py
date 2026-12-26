# accounts/views.py
from wallet.models import Transaction
from django.shortcuts import render, redirect, get_object_or_404

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views import View
from .models import User
from .forms import PhoneLoginForm, CustomerRegistrationForm, PasswordLoginForm



# ===== تابع کمکی ریدایرکت بر اساس نقش =====
def redirect_by_role(user):
    """ریدایرکت کاربر بر اساس نقشش"""
    if user.is_admin_user():#method user toye account/models
        return redirect('admin_dashboard')
    return redirect('customer_home')


class StartPageView(View):
    """
    صفحه شروع - ورود شماره تماس
    """
    template_name = 'accounts/start.html'

    def get(self, request):
        if request.user.is_authenticated:#age login shde bod
            return redirect_by_role(request.user)#befres be safe naghsesh
        form = PhoneLoginForm()# ye nemone khali az form login shomare tamas#shey az class PhoneLoginForm
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = PhoneLoginForm(request.POST)#form por shde
        if form.is_valid():
            phone_number = form.cleaned_data['phone_number']
            try:
                user = User.objects.get(phone_number=phone_number)
                request.session['login_phone'] = phone_number
                return redirect('password_login')
            except User.DoesNotExist:
                request.session['register_phone'] = phone_number #zakhire movaghat bara marhale baed
                return redirect('register') # bere safe sabtnam

        return render(request, self.template_name, {'form': form})


class PasswordLoginView(View):
    """
    صفحه ورود با رمز عبور
    """
    template_name = 'accounts/password_login.html'

    def get(self, request):
        phone_number = request.session.get('login_phone')
        if not phone_number:
            return redirect('start_page')
        form = PasswordLoginForm()
        return render(request, self.template_name, {
            'form': form,
            'phone_number': phone_number
        })

    def post(self, request):
        phone_number = request.session.get('login_phone')
        if not phone_number:
            return redirect('start_page')

        form = PasswordLoginForm(request.POST)
        if form.is_valid():
            password = form.cleaned_data['password']
            user = authenticate(request, phone_number=phone_number, password=password)

            if user is not None:
                login(request, user)
                if 'login_phone' in request.session:
                    del request.session['login_phone']
                messages.success(request, f'Welcome back, {user.get_full_name() or user.phone_number}.')
                return redirect_by_role(user)
            else:
                messages.error(request, 'That password is not right. Try again.')

        return render(request, self.template_name, {
            'form': form,
            'phone_number': phone_number
        })


class RegisterView(View):
    """
    صفحه ثبت‌نام مشتری جدید
    """
    template_name = 'accounts/register.html'

    def get(self, request):
        phone_number = request.session.get('register_phone')#shomare marhale ghabl dar safe login miad
        if not phone_number:#mostaghim khast link ro bezane
            return redirect('start_page')
        form = CustomerRegistrationForm()
        return render(request, self.template_name, {
            'form': form,
            'phone_number': phone_number
        })

    def post(self, request):
        phone_number = request.session.get('register_phone')
        if not phone_number:
            return redirect('start_page')

        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                phone_number=phone_number,
                username=form.cleaned_data['username'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                password=form.cleaned_data['password'],
                role=User.Role.CUSTOMER,
            )
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')#user az backend.py omde(marefi be django

            if 'register_phone' in request.session:
                del request.session['register_phone']

            messages.success(request, 'Your account is ready. Welcome to Velvet Hall.')
            return redirect('customer_home')

        return render(request, self.template_name, {
            'form': form,
            'phone_number': phone_number
        })


class LogoutView(View):
    """
    خروج از حساب کاربری
    """
    def get(self, request):
        logout(request)
        messages.info(request, 'You are logged out.')
        return redirect('start_page')


# ============ صفحات مشتری ============
@login_required(login_url='start_page')
def customer_home(request):
    """صفحه اصلی مشتری"""
    if request.user.is_admin_user():
        return redirect('admin_dashboard')
    from django.utils import timezone
    from movies.models import Movie
    from screenings.models import Screening

    screenings = Screening.objects.select_related('movie', 'cinema', 'showtime').filter(
        is_active=True, date__gte=timezone.localdate()
    )[:20]
    return render(request, 'accounts/customer_home.html', {
        'slides': Movie.for_slideshow(),
        'upcoming': [s for s in screenings if not s.is_past][:5],
    })


# ============ صفحات ادمین ============
@login_required(login_url='start_page')
def admin_dashboard(request):
    """داشبورد ادمین"""
    if not request.user.is_admin_user():
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')
    from django.utils import timezone
    from cinemas.models import Cinema
    from movies.models import Movie
    from reservations.models import Reservation
    from screenings.models import Screening

    screenings = Screening.objects.select_related('movie', 'cinema', 'showtime').filter(
        is_active=True, date__gte=timezone.localdate()
    )
    upcoming = [s for s in screenings if not s.is_past]
    return render(request, 'accounts/admin_dashboard.html', {
        'movie_count': Movie.objects.filter(is_active=True).count(),
        'cinema_count': Cinema.objects.filter(is_active=True).count(),
        'screening_count': len(upcoming),
        'reservation_count': Reservation.objects.filter(status=Reservation.Status.CONFIRMED).count(),
        'customer_count': User.objects.filter(role=User.Role.CUSTOMER).count(),
        'next_screenings': upcoming[:6],
    })


# ============ مدیریت مشتریان (ادمین) ============

@login_required(login_url='start_page')
def customer_list(request):
    """لیست تمام مشتریان - فقط ادمین"""
    if not request.user.is_admin_user():
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    customers = User.objects.filter(role=User.Role.CUSTOMER).order_by('-date_joined')
    return render(request, 'accounts/admin_customer_list.html', {
        'customers': customers,
    })


@login_required(login_url='start_page')
def customer_delete(request, customer_id):
    """حذف مشتری - فقط ادمین و فقط با POST"""
    if not request.user.is_admin_user():
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    try:
        customer = User.objects.get(id=customer_id, role=User.Role.CUSTOMER)
    except User.DoesNotExist:
        messages.error(request, 'That customer no longer exists.')
        return redirect('customer_list')

    if request.method == 'POST':
        customer_name = customer.get_full_name() or customer.phone_number
        customer.delete()
        messages.success(request, f'Customer “{customer_name}” deleted.')
        return redirect('customer_list')

    # اگر GET بود، صفحه تأیید حذف نمایش داده بشه
    return render(request, 'accounts/customer_confirm_delete.html', {
        'customer': customer,
    })

@login_required(login_url='start_page')
def customer_transactions(request, customer_id):
    if not request.user.is_admin_user():
        messages.error(request, 'Only admins can open that page.')
        return redirect('customer_home')

    customer = get_object_or_404(
        User,
        id=customer_id,
        role=User.Role.CUSTOMER
    )

    transactions = Transaction.objects.filter(user=customer).order_by('-created_at')

    return render(request, 'accounts/admin_customer_transactions.html', {
        'customer': customer,
        'transactions': transactions,
    })
