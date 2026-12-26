# accounts/forms.py

from django import forms
from .models import User


class PhoneLoginForm(forms.Form):
    """فرم ورود شماره تماس - صفحه شروع"""
    phone_number = forms.CharField(
        max_length=11,
        min_length=11,
        label='Phone number',
        error_messages={
            'required': 'Enter your phone number.',
            'min_length': 'A phone number has 11 digits.',
            'max_length': 'A phone number has 11 digits.',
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
        label='Password',
        min_length=1,
        error_messages={
            'required': 'Enter your password.',
            'min_length': 'Enter your password.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Your password',
            'dir': 'ltr',
        })
    )


class CustomerRegistrationForm(forms.Form):
    """فرم ثبت‌نام مشتری"""
    first_name = forms.CharField(
        max_length=50,
        label='First name',
        error_messages={
            'required': 'Enter your first name.',
            'max_length': 'Keep your first name to 50 characters.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Mina',
        })
    )

    last_name = forms.CharField(
        max_length=50,
        label='Last name',
        error_messages={
            'required': 'Enter your last name.',
            'max_length': 'Keep your last name to 50 characters.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Rastin',
        })
    )

    username = forms.CharField(
        max_length=30,
        min_length=3,
        label='Username',
        error_messages={
            'required': 'Choose a username.',
            'min_length': 'A username needs at least 3 characters.',
            'max_length': 'Keep your username to 30 characters.',
        },
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'mina_r',
            'dir': 'ltr',
        })
    )

    password = forms.CharField(
        min_length=8,
        label='Password',
        error_messages={
            'required': 'Choose a password.',
            'min_length': 'A password needs at least 8 characters.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'At least 8 characters',
            'dir': 'ltr',
        })
    )

    password_confirm = forms.CharField(
        label='Repeat password',
        error_messages={
            'required': 'Repeat your password.',
        },
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Same password again',
            'dir': 'ltr',
        })
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')#meghdar tamiz shde username
        if User.objects.filter(username=username).exists():#age username ro toye database peyda kard
            raise forms.ValidationError('That username is taken. Try another.')
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm and password != password_confirm:#age har 2 ro vared karde bod ama yeksan nabod
            self.add_error('password_confirm', 'The two passwords do not match.')

        return cleaned_data
