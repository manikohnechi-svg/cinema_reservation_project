from django.contrib import admin
from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'screening', 'seat_count',
        'total_price', 'status', 'created_at'
    ]
    list_filter = ['status', 'created_at']
    search_fields = [
        'user__first_name', 'user__last_name',
        'user__phone_number', 'screening__movie__title'
    ]
    readonly_fields = ['created_at', 'updated_at', 'cancelled_at']
    list_per_page = 20
