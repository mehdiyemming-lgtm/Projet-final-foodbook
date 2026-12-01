from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from .views import accueil


urlpatterns = [
   path("", accueil, name="accueil"),
    path("admin/", admin.site.urls),
    path("menu/", include("menu.urls")),
    path("comptes/", include("comptes.urls")),
    path("reservations/", include("reservations.urls")),
    path("", accueil, name="accueil"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)