# accounts/backends.py
#ezafe shde be setting baraye khondn in backend baraye login
from django.contrib.auth.backends import ModelBackend
from .models import User


class PhoneBackend(ModelBackend):
    """
    Backend احراز هویت با شماره تماس
    """
    def authenticate(self, request, phone_number=None, password=None, **kwargs):#override method
        try:
            user = User.objects.get(phone_number=phone_number)
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            return None
        return None
