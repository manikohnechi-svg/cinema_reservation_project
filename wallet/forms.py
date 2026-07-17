from django import forms
import re


class ChargeAmountForm(forms.Form):
    """فرم وارد کردن مبلغ شارژ"""
    amount = forms.IntegerField(
        min_value=1000,#hadaghal charge pool(value)
        max_value=50000000,
        label='مبلغ شارژ (تومان)',
        error_messages={
            'required': 'لطفاً مبلغ را وارد کنید.',
            'min_value': 'حداقل مبلغ شارژ ۱,۰۰۰ تومان است.',
            'max_value': 'حداکثر مبلغ شارژ ۵۰,۰۰۰,۰۰۰ تومان است.',
            'invalid': 'لطفاً یک عدد معتبر وارد کنید.',
        },
        widget=forms.NumberInput(attrs={
            'class': 'form-control text-center',
            'placeholder': 'مثلاً 50000',
            'dir': 'ltr',
            'min': '1000',
            'style': 'font-size: 1.2rem; letter-spacing: 2px;',
        })
    )


class PaymentGatewayForm(forms.Form):
    """فرم درگاه پرداخت بانکی (شبیه‌سازی شده)"""

    card_number = forms.CharField(
        max_length=19,      # 16 رقم + 3 خط‌تیره احتمالی
        min_length=16,
        label='شماره کارت',
        error_messages={
            'required': 'لطفاً شماره کارت را وارد کنید.',
            'min_length': 'شماره کارت باید ۱۶ رقم باشد.',
            'max_length': 'شماره کارت نامعتبر است.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control text-center',
            'placeholder': '6037 9974 1234 5678',
            'dir': 'ltr',
            'maxlength': '19',
            'style': 'font-size: 1.3rem; letter-spacing: 3px;',
            'autocomplete': 'off',
        })
    )

    cvv2 = forms.CharField(
        min_length=3,
        max_length=4,
        label='CVV2',
        error_messages={
            'required': 'لطفاً CVV2 را وارد کنید.',
            'min_length': 'CVV2 باید ۳ یا ۴ رقم باشد.',
            'max_length': 'CVV2 باید ۳ یا ۴ رقم باشد.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control text-center',
            'placeholder': '123',
            'dir': 'ltr',
            'maxlength': '4',
            'style': 'font-size: 1.2rem; letter-spacing: 3px;',
            'autocomplete': 'off',
        })
    )

    expire_month = forms.ChoiceField(
        choices=[(str(i).zfill(2), str(i).zfill(2)) for i in range(1, 13)],#entekhabi baraye mah
        label='ماه انقضا',
        error_messages={
            'required': 'لطفاً ماه انقضا را انتخاب کنید.',
        },
        widget=forms.Select(attrs={
            'class': 'form-control text-center',
            'dir': 'ltr',
        })
    )

    expire_year = forms.ChoiceField(
        choices=[(str(i), str(i)) for i in range(1404, 1415)],#az beyn sala entekhab konid
        label='سال انقضا',
        error_messages={
            'required': 'لطفاً سال انقضا را انتخاب کنید.',
        },
        widget=forms.Select(attrs={
            'class': 'form-control text-center',
            'dir': 'ltr',
        })
    )

    second_password = forms.CharField(
        min_length=4,
        max_length=12,
        label='رمز دوم (پویا)',
        error_messages={
            'required': 'لطفاً رمز دوم را وارد کنید.',
            'min_length': 'رمز دوم باید حداقل ۴ کاراکتر باشد.',
            'max_length': 'رمز دوم نمی‌تواند بیشتر از ۱۲ کاراکتر باشد.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control text-center',
            'placeholder': '••••••',
            'dir': 'ltr',
            'maxlength': '12',
            'style': 'font-size: 1.2rem; letter-spacing: 3px;',
            'autocomplete': 'off',
        })
    )

    def clean_card_number(self):
        """اعتبارسنجی شماره کارت — فقط ۱۶ رقم"""
        raw = self.cleaned_data['card_number']
        digits = re.sub(r'[\s\-]', '', raw)   # حذف فاصله و خط‌تیره
        if not digits.isdigit():
            raise forms.ValidationError('شماره کارت فقط باید شامل ارقام باشد.')
        if len(digits) != 16:
            raise forms.ValidationError('شماره کارت باید دقیقاً ۱۶ رقم باشد.')
        return digits

    def clean_cvv2(self):
        """اعتبارسنجی CVV2 — ۳ یا ۴ رقم"""
        cvv = self.cleaned_data['cvv2']
        if not cvv.isdigit():
            raise forms.ValidationError('CVV2 فقط باید شامل ارقام باشد.')
        if len(cvv) not in (3, 4):
            raise forms.ValidationError('CVV2 باید ۳ یا ۴ رقم باشد.')
        return cvv

    def clean_second_password(self):
        """اعتبارسنجی رمز دوم — فقط اعداد"""
        pwd = self.cleaned_data['second_password']
        if not pwd.isdigit():
            raise forms.ValidationError('رمز دوم فقط باید شامل ارقام باشد.')
        return pwd
