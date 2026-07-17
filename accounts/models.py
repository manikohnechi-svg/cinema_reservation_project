# accounts/models.py

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
tarid naghsh haye karbari
    """

    class Role(models.TextChoices):
        ADMIN = 'admin', 'ادمین'
        CUSTOMER = 'customer', 'مشتری'

    #vorod ba shomare tamas
    phone_number = models.CharField(
        max_length=11,
        unique=True,
        verbose_name='شماره تماس'
    )

    # نقش کاربر
    role = models.CharField(
        max_length=10,
        choices=Role.choices,#az class role entekhab kon
        default=Role.CUSTOMER,#taein nashde bod moshtarie
        verbose_name='نقش'
    )

    # کیف پول
    wallet_balance = models.DecimalField(
        max_digits=12,#hadaksar pool toye wallet
        decimal_places=0,#adad sahih bedon ashar
        default=0,
        verbose_name='موجودی کیف پول'
    )

    # فیلد username را اختیاری می‌کنیم چون ورود با شماره است
    username = models.CharField(
        max_length=150,
        unique=True,
        blank=True,#por ksrdn ekhtiari
        null=True#mitone to data base null bashe
    )

    # استفاده از شماره تماس برای ورود
    USERNAME_FIELD = 'phone_number'#field login
    REQUIRED_FIELDS = ['username']#baraye sakht superuser(chon username null=True mitone khali bashe)

    class Meta:
        verbose_name = 'کاربر'#baraye pannel admin , formha va ..
        verbose_name_plural = 'کاربران'#jologiri az khodkarsazi nam jam

    def __str__(self):
        return f"{self.get_full_name() or self.phone_number} ({self.get_role_display()})"

    def is_admin_user(self):#age admin bashe True barmigardone
        """بررسی ادمین بودن کاربر"""
        return self.role == self.Role.ADMIN

    def is_customer(self):#age customer bashe True barmigardone
        """بررسی مشتری بودن کاربر"""
        return self.role == self.Role.CUSTOMER
