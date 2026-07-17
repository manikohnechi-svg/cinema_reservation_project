# accounts/forms.py

from django import forms
from .models import User


class PhoneLoginForm(forms.Form):
    """فرم ورود شماره تماس - صفحه شروع"""
    phone_number = forms.CharField(
        max_length=11,
        min_length=11,
        label='شماره تماس',
        error_messages={
            'required': 'لطفاً شماره تماس خود را وارد کنید.',
            'min_length': 'شماره تماس باید ۱۱ رقم باشد.',
            'max_length': 'شماره تماس باید ۱۱ رقم باشد.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',#bara bootstrap
            'placeholder': '09xxxxxxxxx',
            'dir': 'ltr',#neveshtn az chap be rast
        })
    )


class PasswordLoginForm(forms.Form):
    """فرم ورود با رمز عبور"""
    password = forms.CharField(
        label='رمز عبور',
        min_length=1,
        error_messages={
            'required': 'لطفاً رمز عبور خود را وارد کنید.',
            'min_length': 'رمز عبور نمی‌تواند خالی باشد.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'رمز عبور خود را وارد کنید',
            'dir': 'ltr',
        })
    )


class CustomerRegistrationForm(forms.Form):
    """فرم ثبت‌نام مشتری"""
    first_name = forms.CharField(
        max_length=50,
        label='نام',
        error_messages={
            'required': 'لطفاً نام خود را وارد کنید.',
            'max_length': 'نام نمی‌تواند بیشتر از ۵۰ کاراکتر باشد.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'نام',
        })
    )

    last_name = forms.CharField(
        max_length=50,
        label='نام خانوادگی',
        error_messages={
            'required': 'لطفاً نام خانوادگی خود را وارد کنید.',
            'max_length': 'نام خانوادگی نمی‌تواند بیشتر از ۵۰ کاراکتر باشد.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'نام خانوادگی',
        })
    )

    username = forms.CharField(
        max_length=30,
        min_length=3,
        label='نام کاربری',
        error_messages={
            'required': 'لطفاً نام کاربری خود را وارد کنید.',
            'min_length': 'نام کاربری باید حداقل ۳ کاراکتر باشد.',
            'max_length': 'نام کاربری نمی‌تواند بیشتر از ۳۰ کاراکتر باشد.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'نام کاربری',
            'dir': 'ltr',
        })
    )

    password = forms.CharField(
        min_length=8,
        label='رمز عبور',
        error_messages={
            'required': 'لطفاً رمز عبور را وارد کنید.',
            'min_length': 'رمز عبور باید حداقل ۸ کاراکتر باشد.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'حداقل ۸ کاراکتر',
            'dir': 'ltr',
        })
    )

    password_confirm = forms.CharField(
        label='تکرار رمز عبور',
        error_messages={
            'required': 'لطفاً تکرار رمز عبور را وارد کنید.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'تکرار رمز عبور',
            'dir': 'ltr',
        })
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')#meghdar tamiz shde username
        if User.objects.filter(username=username).exists():#age username ro toye database peyda kard
            raise forms.ValidationError('این نام کاربری قبلاً استفاده شده است.')
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm and password != password_confirm:#age har 2 ro vared karde bod ama yeksan nabod
            self.add_error('password_confirm', 'رمز عبور و تکرار آن یکسان نیستند.')

        return cleaned_data
