from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "reservations"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="reservations:creer", permanent=False)),
    # Client
    path("nouvelle/", views.creer_reservation, name="creer"),
    path("disponibilites/", views.disponibilites, name="disponibilites"),
    path("mes-reservations/", views.mes_reservations, name="mes_reservations"),
    path("<int:pk>/annuler/", views.annuler_reservation, name="annuler"),
    path("<int:reservation_pk>/avis/", views.laisser_avis, name="laisser_avis"),
    # Gestionnaire
    path("gestion/", views.gestion_reservations, name="gestion"),
    path("gestion/<int:pk>/", views.detail_reservation_gestion, name="detail_gestion"),
    path(
        "affectations/<int:affectation_pk>/supprimer/",
        views.retirer_affectation,
        name="retirer_affectation",
    ),
    path("avis/moderation/", views.moderation_avis, name="moderation_avis"),
    path("gestion/creneaux/", views.gestion_creneaux, name="gestion_creneaux"),
path("gestion/creneaux/<int:pk>/supprimer/", views.supprimer_creneau, name="supprimer_creneau"),
path("gestion/tables/", views.gestion_tables, name="gestion_tables"),
path("gestion/tables/<int:pk>/supprimer/", views.supprimer_table, name="supprimer_table"),
]