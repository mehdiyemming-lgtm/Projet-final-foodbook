from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Affectation, Avis, Creneau, Reservation, TableResto

Utilisateur = get_user_model()


class ReservationEtDroitsTests(TestCase):
    def setUp(self):
        self.client_user = Utilisateur.objects.create_user(
            username="client_test",
            email="client_test@example.com",
            password="Password123!",
            role=Utilisateur.Role.CLIENT,
        )
        self.gestionnaire_user = Utilisateur.objects.create_user(
            username="gestionnaire_test",
            email="gestionnaire_test@example.com",
            password="Password123!",
            role=Utilisateur.Role.GESTIONNAIRE,
        )
        self.creneau = Creneau.objects.create(
            heure_debut=time(12, 0),
            heure_fin=time(14, 0),
        )
        self.table = TableResto.objects.create(numero=1, capacite=4)

    def test_creneau_fin_apres_debut(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Creneau.objects.create(
                    heure_debut=time(16, 0),
                    heure_fin=time(14, 0),
                )

    def test_affectation_unique_par_reservation(self):
        resa = Reservation.objects.create(
            date=date.today() + timedelta(days=1),
            nombre_places=2,
            utilisateur=self.client_user,
            creneau=self.creneau,
        )
        Affectation.objects.create(reservation=resa, table=self.table)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Affectation.objects.create(reservation=resa, table=self.table)

    def test_un_seul_avis_par_reservation(self):
        resa = Reservation.objects.create(
            date=date.today() + timedelta(days=1),
            nombre_places=2,
            utilisateur=self.client_user,
            creneau=self.creneau,
        )
        Avis.objects.create(reservation=resa, note=5, commentaire="Très bon")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Avis.objects.create(reservation=resa, note=3, commentaire="Deuxième avis")

    def test_acces_gestion_reserve_au_gestionnaire(self):
        url = reverse("reservations:gestion")

        self.client.force_login(self.client_user)
        reponse_client = self.client.get(url)
        self.assertEqual(reponse_client.status_code, 403)

        self.client.force_login(self.gestionnaire_user)
        reponse_gestionnaire = self.client.get(url)
        self.assertEqual(reponse_gestionnaire.status_code, 200)