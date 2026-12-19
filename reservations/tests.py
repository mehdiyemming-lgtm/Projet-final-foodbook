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

class ReservationTablesCreneauxTests(TestCase):
    """Le client voit les tables libres et une table ne peut être prise
    qu'une seule fois par date et par créneau."""

    def setUp(self):
        self.client_a = Utilisateur.objects.create_user(
            username="client_a", email="a@example.com", password="Password123!",
            role=Utilisateur.Role.CLIENT,
        )
        self.client_b = Utilisateur.objects.create_user(
            username="client_b", email="b@example.com", password="Password123!",
            role=Utilisateur.Role.CLIENT,
        )
        self.creneau = Creneau.objects.create(heure_debut=time(19, 0), heure_fin=time(20, 30))
        self.autre_creneau = Creneau.objects.create(heure_debut=time(21, 0), heure_fin=time(22, 30))
        self.table_4 = TableResto.objects.create(numero=1, capacite=4)
        self.table_2 = TableResto.objects.create(numero=2, capacite=2)
        self.jour = date.today() + timedelta(days=1)
        self.url = reverse("reservations:creer")

    def _reserver(self, utilisateur, tables, creneau=None, places=2):
        self.client.force_login(utilisateur)
        return self.client.post(self.url, {
            "date": self.jour.isoformat(),
            "creneau": (creneau or self.creneau).pk,
            "nombre_places": places,
            "tables_choisies": [t.pk for t in tables],
            "prenom": "Jean", "nom": "Test",
        })

    def test_reservation_avec_table(self):
        reponse = self._reserver(self.client_a, [self.table_4])
        self.assertRedirects(reponse, reverse("reservations:mes_reservations"))
        resa = Reservation.objects.get()
        self.assertEqual(list(resa.tables.all()), [self.table_4])

    def test_meme_table_meme_creneau_refusee_pour_un_autre_client(self):
        self._reserver(self.client_a, [self.table_4])
        reponse = self._reserver(self.client_b, [self.table_4])
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "déjà réservée")
        self.assertEqual(Reservation.objects.count(), 1)

    def test_meme_table_autre_creneau_acceptee(self):
        self._reserver(self.client_a, [self.table_4])
        self._reserver(self.client_b, [self.table_4], creneau=self.autre_creneau)
        self.assertEqual(Reservation.objects.count(), 2)

    def test_meme_client_meme_creneau_refuse(self):
        self._reserver(self.client_a, [self.table_4])
        reponse = self._reserver(self.client_a, [self.table_2])
        self.assertContains(reponse, "déjà une réservation sur ce créneau")
        self.assertEqual(Reservation.objects.count(), 1)

    def test_capacite_insuffisante(self):
        reponse = self._reserver(self.client_a, [self.table_2], places=4)
        self.assertContains(reponse, "Ajoutez une table")
        self.assertEqual(Reservation.objects.count(), 0)

    def test_base_de_donnees_interdit_le_doublon(self):
        # Simule deux clients qui valident au même instant : la base refuse le second.
        r1 = Reservation.objects.create(date=self.jour, nombre_places=2,
                                        utilisateur=self.client_a, creneau=self.creneau)
        r2 = Reservation.objects.create(date=self.jour, nombre_places=2,
                                        utilisateur=self.client_b, creneau=self.creneau)
        Affectation.objects.create(reservation=r1, table=self.table_4)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Affectation.objects.create(reservation=r2, table=self.table_4)

    def test_annulation_libere_la_table(self):
        self._reserver(self.client_a, [self.table_4])
        resa = Reservation.objects.get()
        self.client.post(reverse("reservations:annuler", args=[resa.pk]))
        reponse = self._reserver(self.client_b, [self.table_4])
        self.assertRedirects(reponse, reverse("reservations:mes_reservations"))

    def test_disponibilites_json(self):
        self._reserver(self.client_a, [self.table_4])
        self.client.force_login(self.client_b)
        reponse = self.client.get(reverse("reservations:disponibilites"),
                                  {"date": self.jour.isoformat()})
        data = reponse.json()
        self.assertEqual(data["occupees"][str(self.creneau.pk)], [self.table_4.pk])
        self.assertEqual(data["occupees"][str(self.autre_creneau.pk)], [])

    def test_page_reservation_affiche_les_tables(self):
        self.client.force_login(self.client_a)
        reponse = self.client.get(self.url)
        self.assertContains(reponse, "Quelle table ?")
        self.assertContains(reponse, 'name="tables_choisies"', count=2)
