from django.urls import path
from . import views
#
urlpatterns = [
    path('', views.wallet_dashboard, name='wallet_dashboard'),
    path('charge/', views.charge_amount, name='charge_amount'),
    path('payment/', views.payment_gateway, name='payment_gateway'),
    path('payment/cancel/', views.payment_cancel, name='payment_cancel'),
]
