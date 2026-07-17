from django.urls import path
from . import views

urlpatterns = [
    # ادمین - سینماها
    path('admin/list/', views.admin_cinema_list, name='admin_cinema_list'),
    path('admin/create/', views.admin_cinema_create, name='admin_cinema_create'),
    path('admin/edit/<int:pk>/', views.admin_cinema_edit, name='admin_cinema_edit'),
    path('admin/delete/<int:pk>/', views.admin_cinema_delete, name='admin_cinema_delete'),

    # مشتری
    path('list/', views.customer_cinema_list, name='customer_cinema_list'),
    path('detail/<int:pk>/', views.customer_cinema_detail, name='customer_cinema_detail'),
]
