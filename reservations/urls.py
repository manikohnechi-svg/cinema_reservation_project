from django.urls import path
from . import views

urlpatterns = [
    # ── مشتری ──
    path('create/<int:screening_id>/', views.reservation_create, name='reservation_create'),
    path('confirm/', views.reservation_confirm, name='reservation_confirm'),
    path('success/<int:reservation_id>/', views.reservation_success, name='reservation_success'),
    path('my/', views.my_reservations, name='my_reservations'),
    path('cancel/<int:reservation_id>/', views.reservation_cancel, name='reservation_cancel'),

    # ── عمومی — استعلام با کد پیگیری ──
    path('track/', views.reservation_track, name='reservation_track'),

    # ── ادمین ──
    path('admin/list/', views.admin_reservation_list, name='admin_reservation_list'),

]
