from django.contrib import admin
from .models import Screening


@admin.register(Screening)
class ScreeningAdmin(admin.ModelAdmin):
    list_display = ['movie', 'cinema', 'date', 'start_time', 'price', 'remaining_capacity', 'is_active']
    list_filter = ['cinema', 'date', 'is_active']
    search_fields = ['movie__title', 'cinema__name']
    list_editable = ['is_active']
