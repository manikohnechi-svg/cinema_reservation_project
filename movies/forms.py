from django import forms
from .models import Movie, Genre


class MovieForm(forms.ModelForm):
    """فرم ایجاد و ویرایش فیلم"""

    class Meta:
        model = Movie
        fields = ['title', 'summary', 'genre', 'director', 'cast', 'duration', 'poster', 'backdrop']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Film title',
            }),
            'summary': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'What happens, in two or three sentences',
                'rows': 4,
            }),
            'genre': forms.Select(attrs={
                'class': 'form-select',
            }),
            'director': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Director',
            }),
            'cast': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Names, separated by commas',
            }),
            'duration': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '120',
                'min': '1',
            }),
            'poster': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'backdrop': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
        error_messages = {
            'title': {
                'required': 'Enter the title.',
                'max_length': 'Keep the title to 200 characters.',
            },
            'summary': {
                'required': 'Enter the story.',
            },
            'director': {
                'required': 'Enter the director.',
                'max_length': 'Keep the director to 200 characters.',
            },
            'cast': {
                'required': 'Enter the cast.',
                'max_length': 'Keep the cast to 500 characters.',
            },
            'duration': {
                'required': 'Enter the running time.',
                'invalid': 'Enter a whole number.',
                'min_value': 'A film runs for at least 1 minute.',
            },
        }


class MovieSearchForm(forms.Form):
    """فرم جستجوی فیلم"""
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Film title',
        }),
        label='Search',
    )
