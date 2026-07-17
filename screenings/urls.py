from django.urls import path
from . import views

urlpatterns = [
    # ──── API ────
    path('api/cinema/<int:cinema_id>/showtimes/',
         views.api_cinema_showtimes, name='api_cinema_showtimes'),
    path('api/movie/<int:movie_id>/duration/',
         views.api_movie_duration, name='api_movie_duration'),

    # ──── ادمین ────
    path('admin/list/', views.admin_screening_list, name='admin_screening_list'),
    path('admin/create/', views.admin_screening_create, name='admin_screening_create'),
    path('admin/edit/<int:pk>/', views.admin_screening_edit, name='admin_screening_edit'),
    path('admin/delete/<int:pk>/', views.admin_screening_delete, name='admin_screening_delete'),

    # ──── مشتری ────
    path('list/', views.customer_screening_list, name='customer_screening_list'),
    path('detail/<int:pk>/', views.customer_screening_detail, name='customer_screening_detail'),
]
