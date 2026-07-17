from django import forms
from .models import Movie, Genre


class MovieForm(forms.ModelForm):
    """فرم ایجاد و ویرایش فیلم"""

    class Meta:
        model = Movie
        fields = ['title', 'summary', 'genre', 'director', 'cast', 'duration']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'عنوان فیلم را وارد کنید',
            }),
            'summary': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'خلاصه داستان فیلم',
                'rows': 4,
            }),
            'genre': forms.Select(attrs={
                'class': 'form-select',
            }),
            'director': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'نام کارگردان',
            }),
            'cast': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'نام بازیگران (با کاما جدا کنید)',
            }),
            'duration': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'مثلاً ۱۲۰',
                'min': '1',
            }),
        }
        error_messages = {
            'title': {
                'required': 'عنوان فیلم الزامی است.',
                'max_length': 'عنوان فیلم نمی‌تواند بیشتر از ۲۰۰ کاراکتر باشد.',
            },
            'summary': {
                'required': 'خلاصه داستان الزامی است.',
            },
            'director': {
                'required': 'نام کارگردان الزامی است.',
                'max_length': 'نام کارگردان نمی‌تواند بیشتر از ۲۰۰ کاراکتر باشد.',
            },
            'cast': {
                'required': 'نام بازیگران الزامی است.',
                'max_length': 'نام بازیگران نمی‌تواند بیشتر از ۵۰۰ کاراکتر باشد.',
            },
            'duration': {
                'required': 'مدت زمان فیلم الزامی است.',
                'invalid': 'لطفاً یک عدد صحیح وارد کنید.',
                'min_value': 'مدت زمان فیلم باید حداقل ۱ دقیقه باشد.',
            },
        }


class MovieSearchForm(forms.Form):
    """فرم جستجوی فیلم"""
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'جستجوی فیلم بر اساس عنوان...',
        }),
        label='جستجو',
    )
