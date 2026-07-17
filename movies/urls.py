from django.urls import path
from . import views

urlpatterns = [
    # ادمین
    path('admin/list/', views.admin_movie_list, name='admin_movie_list'),
    path('admin/create/', views.admin_movie_create, name='admin_movie_create'),
    path('admin/edit/<int:pk>/', views.admin_movie_edit, name='admin_movie_edit'),
    path('admin/delete/<int:pk>/', views.admin_movie_delete, name='admin_movie_delete'),

    # مشتری
    path('list/', views.customer_movie_list, name='customer_movie_list'),
    path('detail/<int:pk>/', views.customer_movie_detail, name='customer_movie_detail'),
]
