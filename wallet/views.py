from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Transaction
from .forms import ChargeAmountForm, PaymentGatewayForm
import jdatetime


# ═══════════════════════════════════════════════════════════════
#  💰  داشبورد کیف پول
# ═══════════════════════════════════════════════════════════════

@login_required(login_url='start_page')
def wallet_dashboard(request):
    """صفحه اصلی کیف پول — موجودی + تاریخچه تراکنش‌ها"""
    if request.user.role != 'customer':
        messages.error(request, 'فقط مشتریان به کیف پول دسترسی دارند.')
        return redirect('admin_dashboard')

    transactions = Transaction.objects.filter(user=request.user).order_by('-created_at')[:20]#neshon dadn trakonesh ha be karbar

    transaction_list = []
    for tx in transactions:
        try:
            jalali = jdatetime.datetime.fromgregorian(
                datetime=tx.created_at
            ).strftime('%Y/%m/%d — %H:%M')#neshon dadn tarikh saat tarakonesh be moshtari
        except Exception:
            jalali = str(tx.created_at)

        transaction_list.append({
            'tx': tx,
            'jalali': jalali,
            'is_income': tx.transaction_type in (#age noe tarakonesh har kodom az in zir bood daramad hesab mishe
                Transaction.Type.CHARGE,
                Transaction.Type.REFUND_CUSTOMER,
                Transaction.Type.REFUND_ADMIN,
            ),
        })

    context = {
        'wallet_balance': request.user.wallet_balance,
        'transaction_list': transaction_list,
    }
    return render(request, 'wallet/wallet_dashboard.html', context)


# ═══════════════════════════════════════════════════════════════
#  💳  مرحله ۱ — وارد کردن مبلغ شارژ
# ═══════════════════════════════════════════════════════════════

@login_required(login_url='start_page')
def charge_amount(request):
    """مرحله ۱: وارد کردن مبلغ شارژ"""
    if request.user.role != 'customer':
        messages.error(request, 'فقط مشتریان می‌توانند کیف پول را شارژ کنند.')
        return redirect('admin_dashboard')

    if request.method == 'POST':
        form = ChargeAmountForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data['amount']
            request.session['charge_amount'] = amount#save movaghat
            return redirect('payment_gateway')
    else:#GET
        form = ChargeAmountForm()

    context = {
        'form': form,
        'wallet_balance': request.user.wallet_balance,
    }
    return render(request, 'wallet/charge_amount.html', context)


# ═══════════════════════════════════════════════════════════════
#  مرحله ۲ — درگاه پرداخت (شبیه‌سازی)
# ═══════════════════════════════════════════════════════════════

@login_required(login_url='start_page')
def payment_gateway(request):
    """مرحله ۲: درگاه پرداخت بانکی (شبیه‌سازی شده)"""
    if request.user.role != 'customer':
        messages.error(request, 'دسترسی غیرمجاز.')
        return redirect('admin_dashboard')

    amount = request.session.get('charge_amount')
    if not amount:
        messages.error(request, 'لطفاً ابتدا مبلغ شارژ را وارد کنید.')
        return redirect('charge_amount')

    if request.method == 'POST':
        form = PaymentGatewayForm(request.POST)
        if form.is_valid():
            # ── شارژ موجودی ──
            user = request.user
            user.wallet_balance += amount
            user.save(update_fields=['wallet_balance'])

            # ── ثبت لاگ تراکنش ──
            Transaction.log_charge(user=user, amount=amount)

            # ── پاک‌سازی سشن ──
            del request.session['charge_amount']

            messages.success(
                request,
                f'کیف پول شما با موفقیت به مبلغ {amount:,} تومان شارژ شد. '
                f'موجودی فعلی: {user.wallet_balance:,} تومان'
            )
            return redirect('wallet_dashboard')
    else:
        form = PaymentGatewayForm()

    context = {
        'form': form,
        'amount': amount,
    }
    return render(request, 'wallet/payment_gateway.html', context)


# ═══════════════════════════════════════════════════════════════
#  ❌  انصراف از پرداخت
# ═══════════════════════════════════════════════════════════════

@login_required(login_url='start_page')
def payment_cancel(request):
    """انصراف از پرداخت — برگشت به داشبورد کیف پول"""
    if 'charge_amount' in request.session:
        del request.session['charge_amount']
    messages.info(request, 'پرداخت لغو شد.')
    return redirect('wallet_dashboard')
