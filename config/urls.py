# config/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(url='/accounts/', permanent=False)),
    path('django-admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('cinemas/', include('cinemas.urls')),
    path('movies/', include('movies.urls')),
    path('screenings/', include('screenings.urls')),
    path('reservations/', include('reservations.urls')),
    path('wallet/', include('wallet.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
