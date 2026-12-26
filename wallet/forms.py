from django import forms
import re
from datetime import date


class ChargeAmountForm(forms.Form):
    """فرم وارد کردن مبلغ شارژ"""
    amount = forms.IntegerField(
        min_value=1000,#hadaghal charge pool(value)
        max_value=50000000,
        label='Amount (Toman)',
        error_messages={
            'required': 'Enter an amount.',
            'min_value': 'The smallest top-up is 1,000 Toman.',
            'max_value': 'The largest top-up is 50,000,000 Toman.',
            'invalid': 'Enter a whole number.',
        },
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '50000',
            'dir': 'ltr',
            'min': '1000',
        })
    )


class PaymentGatewayForm(forms.Form):
    """فرم درگاه پرداخت بانکی (شبیه‌سازی شده)"""

    card_number = forms.CharField(
        max_length=19,      # 16 رقم + 3 خط‌تیره احتمالی
        min_length=16,
        label='Card number',
        error_messages={
            'required': 'Enter the card number.',
            'min_length': 'A card number has 16 digits.',
            'max_length': 'A card number has 16 digits.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '6037 9974 1234 5678',
            'dir': 'ltr',
            'maxlength': '19',
            'autocomplete': 'off',
        })
    )

    cvv2 = forms.CharField(
        min_length=3,
        max_length=4,
        label='CVV2',
        error_messages={
            'required': 'Enter the CVV2.',
            'min_length': 'CVV2 has 3 or 4 digits.',
            'max_length': 'CVV2 has 3 or 4 digits.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '123',
            'dir': 'ltr',
            'maxlength': '4',
            'autocomplete': 'off',
        })
    )

    expire_month = forms.ChoiceField(
        choices=[(str(i).zfill(2), str(i).zfill(2)) for i in range(1, 13)],#entekhabi baraye mah
        label='Expiry month',
        error_messages={
            'required': 'Choose the month.',
        },
        widget=forms.Select(attrs={
            'class': 'form-control',
            'dir': 'ltr',
        })
    )

    expire_year = forms.ChoiceField(
        choices=lambda: [(str(y), str(y)) for y in range(date.today().year, date.today().year + 11)],#az beyn sala entekhab konid
        label='Expiry year',
        error_messages={
            'required': 'Choose the year.',
        },
        widget=forms.Select(attrs={
            'class': 'form-control',
            'dir': 'ltr',
        })
    )

    second_password = forms.CharField(
        min_length=4,
        max_length=12,
        label='One-time password',
        error_messages={
            'required': 'Enter the one-time password.',
            'min_length': 'The one-time password has at least 4 digits.',
            'max_length': 'The one-time password has at most 12 digits.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '••••••',
            'dir': 'ltr',
            'maxlength': '12',
            'autocomplete': 'off',
        })
    )

    def clean_card_number(self):
        """اعتبارسنجی شماره کارت — فقط ۱۶ رقم"""
        raw = self.cleaned_data['card_number']
        digits = re.sub(r'[\s\-]', '', raw)   # حذف فاصله و خط‌تیره
        if not digits.isdigit():
            raise forms.ValidationError('Use digits only.')
        if len(digits) != 16:
            raise forms.ValidationError('A card number has 16 digits.')
        return digits

    def clean_cvv2(self):
        """اعتبارسنجی CVV2 — ۳ یا ۴ رقم"""
        cvv = self.cleaned_data['cvv2']
        if not cvv.isdigit():
            raise forms.ValidationError('Use digits only.')
        if len(cvv) not in (3, 4):
            raise forms.ValidationError('CVV2 has 3 or 4 digits.')
        return cvv

    def clean_second_password(self):
        """اعتبارسنجی رمز دوم — فقط اعداد"""
        pwd = self.cleaned_data['second_password']
        if not pwd.isdigit():
            raise forms.ValidationError('Use digits only.')
        return pwd
