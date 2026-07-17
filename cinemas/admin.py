from django.contrib import admin
from .models import Cinema


@admin.register(Cinema)
class CinemaAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'capacity', 'phone', 'is_active']
    list_filter = ['city', 'is_active']
    search_fields = ['name', 'city']
