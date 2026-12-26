from django import forms
from .models import Reservation


class ReservationForm(forms.Form):
    """فرم رزرو بلیط"""

    seat_count = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1,
        label='Seats',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': '10',
        }),
        error_messages={
            'required': 'Choose how many seats.',
            'min_value': 'Book at least 1 seat.',
            'max_value': 'One booking holds up to 10 seats.',
            'invalid': 'Enter a whole number.',
        }
    )
