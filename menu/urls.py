from django.urls import path

from . import views

app_name = "menu"

urlpatterns = [
    path("", views.liste_menu, name="liste"),
]