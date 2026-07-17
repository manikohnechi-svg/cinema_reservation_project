# accounts/urls.py

from django.urls import path
from . import views

urlpatterns = [#masir dehi class haye view
    # صفحات عمومی
    path('', views.StartPageView.as_view(), name='start_page'),
    path('login/', views.PasswordLoginView.as_view(), name='password_login'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('logout/', views.LogoutView.as_view(), name='logout'),

    # صفحات مشتری
    path('home/', views.customer_home, name='customer_home'),

    # صفحات ادمین
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/customers/', views.customer_list, name='customer_list'),
    path('admin-panel/customers/<int:customer_id>/delete/', views.customer_delete, name='customer_delete'),
    path(
        'admin-panel/customers/<int:customer_id>/transactions/',
        views.customer_transactions,
        name='customer_transactions'
    ),
]
