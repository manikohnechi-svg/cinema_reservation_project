from django import forms
from .models import Screening
from cinemas.models import Cinema, ShowTime
from movies.models import Movie
import jdatetime


class ScreeningForm(forms.ModelForm):
    """فرم ایجاد/ویرایش برنامه اکران"""

    # فیلد تاریخ شمسی به صورت متنی
    jalali_date = forms.CharField(
        label='تاریخ نمایش (شمسی)',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'مثال: 1404/12/15',
            'dir': 'ltr',
        }),
        help_text='فرمت: سال/ماه/روز (شمسی) - مثال: 1404/12/15',
        error_messages={
            'required': 'لطفاً تاریخ نمایش را وارد کنید.',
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
                'placeholder': 'خالی = ظرفیت سینما',
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
        error_messages = {
            'cinema': {
                'required': 'لطفاً یک سینما انتخاب کنید.',
                'invalid_choice': 'سینمای انتخاب‌شده نامعتبر است.',
            },
            'movie': {
                'required': 'لطفاً یک فیلم انتخاب کنید.',
                'invalid_choice': 'فیلم انتخاب‌شده نامعتبر است.',
            },
            'showtime': {
                'required': 'لطفاً یک سانس انتخاب کنید.',
                'invalid_choice': 'سانس انتخاب‌شده نامعتبر است.',
            },
            'price': {
                'required': 'لطفاً قیمت بلیط را وارد کنید.',
                'invalid': 'لطفاً یک عدد معتبر وارد کنید.',
                'min_value': 'قیمت بلیط نمی‌تواند منفی باشد.',
            },
            'capacity': {
                'invalid': 'لطفاً یک عدد معتبر وارد کنید.',
                'min_value': 'ظرفیت باید حداقل ۱ باشد.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # فقط سینماهای فعال
        self.fields['cinema'].queryset = Cinema.objects.filter(is_active=True)
        self.fields['cinema'].empty_label = '--- ابتدا سینما را انتخاب کنید ---'

        # همه فیلم‌ها
        self.fields['movie'].queryset = Movie.objects.all()
        self.fields['movie'].empty_label = '--- فیلم را انتخاب کنید ---'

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

        self.fields['showtime'].empty_label = '--- ابتدا سینما را انتخاب کنید ---'

        # اگه ویرایش باشه، تاریخ شمسی رو از date میلادی استخراج کن
        if self.instance and self.instance.pk and self.instance.date:
            try:
                jdate = jdatetime.date.fromgregorian(date=self.instance.date)
                self.fields['jalali_date'].initial = jdate.strftime('%Y/%m/%d')
            except Exception:
                self.fields['jalali_date'].initial = ''

    def clean_jalali_date(self):
        """تبدیل تاریخ شمسی به میلادی"""
        jalali_str = self.cleaned_data.get('jalali_date', '').strip()
        if not jalali_str:
            raise forms.ValidationError('تاریخ نمایش الزامی است.')

        try:
            parts = jalali_str.replace('-', '/').split('/')
            if len(parts) != 3:
                raise ValueError
            year = int(parts[0])
            month = int(parts[1])
            day = int(parts[2])
            jdate = jdatetime.date(year, month, day)
            return jdate.togregorian()
        except (ValueError, OverflowError):
            raise forms.ValidationError('فرمت تاریخ نامعتبر است. مثال صحیح: 1404/12/15')

    def clean(self):
        """اعتبارسنجی اضافی فرم"""
        cleaned_data = super().clean()
        cinema = cleaned_data.get('cinema')
        showtime = cleaned_data.get('showtime')

        # بررسی اینکه سانس متعلق به سینمای انتخاب‌شده باشه
        if cinema and showtime:
            if showtime.cinema_id != cinema.id:
                raise forms.ValidationError(
                    'سانس انتخاب‌شده متعلق به سینمای انتخاب‌شده نیست.'
                )

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.date = self.cleaned_data['jalali_date']
        if commit:
            instance.save()
        return instance


class ScreeningSearchForm(forms.Form):
    """فرم جستجو و فیلتر برنامه اکران"""

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'نام فیلم یا سینما...',
        })
    )
    cinema = forms.ModelChoiceField(
        queryset=Cinema.objects.filter(is_active=True),
        required=False,
        empty_label='همه سینماها',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '1404/12/15',
            'dir': 'ltr',
        }),
        label='تاریخ (شمسی)'
    )
