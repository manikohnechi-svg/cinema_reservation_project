from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet
from .models import Cinema, ShowTime


class CinemaForm(forms.ModelForm):
    class Meta:
        model = Cinema
        fields = ['name', 'city', 'address', 'phone', 'image', 'capacity', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Cinema name'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'City'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Full address',
                'rows': 3
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Box office number'
            }),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
            'capacity': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Seats',
                'min': 1
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def clean_capacity(self):
        capacity = self.cleaned_data.get('capacity')
        if capacity is not None and capacity <= 0:
            raise forms.ValidationError('A hall needs at least 1 seat.')
        return capacity


class ShowTimeForm(forms.ModelForm):
    """
    فرم سانس با فیلد time غیراجباری
    تا فرم‌های خالی اضافه (extra) خطا ندن
    """

    # 🔑 کلید حل مشکل: فیلد time رو required=False میکنیم
    time = forms.TimeField(
        required=False,  # ← این خط مهمه!
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time',
        }),
        label='Start time'
    )

    class Meta:
        model = ShowTime
        fields = ['time', 'label', 'is_active']
        widgets = {
            'label': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Matinee'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        time_val = cleaned_data.get('time')
        label_val = cleaned_data.get('label', '').strip() if cleaned_data.get('label') else ''

        # آیا این فرم برای حذف علامت‌گذاری شده؟
        is_delete = cleaned_data.get('DELETE', False)

        # اگر حذف‌شده → بیخیال validation
        if is_delete:
            return cleaned_data

        # آیا فرم کاملاً خالیه؟
        is_empty = (not time_val) and (not label_val)

        if is_empty:
            # فرم خالیه → مشکلی نیست، فقط ذخیره نمیشه
            return cleaned_data

        # اگر label پر شده ولی time خالیه → خطا
        if label_val and not time_val:
            raise forms.ValidationError('A named slot also needs a start time.')

        return cleaned_data

    def has_changed(self):
        """
        اگر فرم خالیه، بگو تغییر نکرده تا ذخیره نشه
        """
        # اگر فرم جدیده (instance نداره) و time خالیه → تغییر نکرده
        if not self.instance.pk:
            time_val = self.data.get(self.add_prefix('time'), '').strip()
            if not time_val:
                return False
        return super().has_changed()


class BaseShowTimeFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        valid_count = 0
        active_times = []

        for form in self.forms:
            # فرم بدون cleaned_data → رد
            if not hasattr(form, 'cleaned_data') or not form.cleaned_data:
                continue

            # فرم حذف‌شده → رد
            if form.cleaned_data.get('DELETE', False):
                continue

            time_val = form.cleaned_data.get('time')

            # فرم بدون time (یعنی خالیه) → رد
            if not time_val:
                continue

            valid_count += 1

            # چک تکراری بودن
            is_active = form.cleaned_data.get('is_active', True)
            if is_active:
                if time_val in active_times:
                    raise forms.ValidationError(
                        f'{time_val.strftime("%H:%M")} is listed twice. Each slot needs its own time.'
                    )
                active_times.append(time_val)

        # حالت ایجاد: حداقل ۱ سانس لازمه
        is_creating = not self.instance.pk
        if is_creating and valid_count < 1:
            raise forms.ValidationError('Add at least 1 time slot to create a cinema.')


def get_showtime_formset(extra=1):
    return inlineformset_factory(
        Cinema,
        ShowTime,
        form=ShowTimeForm,
        formset=BaseShowTimeFormSet,
        extra=extra,
        can_delete=True,
        min_num=0,
        validate_min=False,
    )


ShowTimeFormSet = get_showtime_formset(extra=1)
