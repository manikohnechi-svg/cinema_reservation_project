from django import forms
from .models import Reservation


class ReservationForm(forms.Form):
    """فرم رزرو بلیط"""

    seat_count = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1,
        label='تعداد صندلی',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': '10',
        }),
        error_messages={
            'required': 'لطفاً تعداد صندلی را وارد کنید.',
            'min_value': 'حداقل ۱ صندلی باید رزرو شود.',
            'max_value': 'حداکثر ۱۰ صندلی در هر رزرو.',
            'invalid': 'لطفاً یک عدد معتبر وارد کنید.',
        }
    )
