from django import forms
from .models import Screening
from cinemas.models import Cinema, ShowTime
from movies.models import Movie


class ScreeningForm(forms.ModelForm):
    """فرم ایجاد/ویرایش برنامه اکران"""

    # تاریخ میلادی با انتخابگر تاریخ مرورگر
    show_date = forms.DateField(
        label='Show date',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={
            'class': 'form-control',
            'type': 'date',
        }),
        error_messages={
            'required': 'Choose the show date.',
            'invalid': 'Enter the date as year-month-day, for example 2027-01-15.',
        }
    )

    class Meta:
        model = Screening
        fields = ['cinema', 'movie', 'showtime', 'price', 'capacity', 'is_active']
        widgets = {
            'cinema': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_cinema',
            }),
            'movie': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_movie',
            }),
            'showtime': forms.Select(attrs={
                'class': 'form-select',
                'id': 'id_showtime',
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
            }),
            'capacity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Every seat in the hall',
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
        error_messages = {
            'cinema': {
                'required': 'Choose a cinema.',
                'invalid_choice': 'Choose a cinema from the list.',
            },
            'movie': {
                'required': 'Choose a film.',
                'invalid_choice': 'Choose a film from the list.',
            },
            'showtime': {
                'required': 'Choose a time slot.',
                'invalid_choice': 'Choose a time slot from the list.',
            },
            'price': {
                'required': 'Enter the ticket price.',
                'invalid': 'Enter a whole number.',
                'min_value': 'The price cannot be below 0.',
            },
            'capacity': {
                'invalid': 'Enter a whole number.',
                'min_value': 'Put at least 1 seat on sale.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # فقط سینماهای فعال
        self.fields['cinema'].queryset = Cinema.objects.filter(is_active=True)
        self.fields['cinema'].empty_label = 'Choose a cinema first'

        # همه فیلم‌ها
        self.fields['movie'].queryset = Movie.objects.all()
        self.fields['movie'].empty_label = 'Choose a film'

        # سانس‌ها: اگر ویرایش باشه و سینما داریم، سانس‌های اون سینما رو نشون بده
        if self.instance and self.instance.pk and self.instance.cinema_id:
            self.fields['showtime'].queryset = ShowTime.objects.filter(
                cinema=self.instance.cinema,
                is_active=True
            )
        elif 'cinema' in self.data:
            # وقتی فرم POST میشه و سینما انتخاب شده
            try:
                cinema_id = int(self.data.get('cinema'))
                self.fields['showtime'].queryset = ShowTime.objects.filter(
                    cinema_id=cinema_id,
                    is_active=True
                )
            except (ValueError, TypeError):
                self.fields['showtime'].queryset = ShowTime.objects.none()
        else:
            self.fields['showtime'].queryset = ShowTime.objects.none()

        self.fields['showtime'].empty_label = 'Choose a cinema first'

        # اگه ویرایش باشه، تاریخ فعلی رو نشون بده
        if self.instance and self.instance.pk and self.instance.date:
            self.fields['show_date'].initial = self.instance.date

    def clean(self):
        """اعتبارسنجی اضافی فرم"""
        cleaned_data = super().clean()
        cinema = cleaned_data.get('cinema')
        showtime = cleaned_data.get('showtime')

        # بررسی اینکه سانس متعلق به سینمای انتخاب‌شده باشه
        if cinema and showtime:
            if showtime.cinema_id != cinema.id:
                raise forms.ValidationError(
                    'That time slot belongs to another cinema.'
                )

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.date = self.cleaned_data['show_date']
        if commit:
            instance.save()
        return instance


class ScreeningSearchForm(forms.Form):
    """فرم جستجو و فیلتر برنامه اکران"""

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Film or cinema',
        })
    )
    cinema = forms.ModelChoiceField(
        queryset=Cinema.objects.filter(is_active=True),
        required=False,
        empty_label='All cinemas',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        label='Date'
    )
