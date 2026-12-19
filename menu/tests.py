from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Categorie, Plat


class CarteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("charge_carte", verbosity=0)

    def test_plats_de_l_accueil_dans_la_carte(self):
        for nom in ["Ndolé", "Eru", "Poulet DG", "Taro sauce jaune", "Poisson braisé", "Fried Rice"]:
            self.assertTrue(
                Plat.objects.filter(
                    nom=nom, visible=True, categorie__nom="Spécialités camerounaises"
                ).exists(),
                nom,
            )

    def test_charge_carte_relancable_sans_doublon(self):
        avant = Plat.objects.count()
        call_command("charge_carte", verbosity=0)
        self.assertEqual(Plat.objects.count(), avant)

    def test_ancien_poisson_braise_masque(self):
        cat = Categorie.objects.get(nom="Plats principaux et sizzling")
        Plat.objects.create(categorie=cat, nom="Poisson braisé", prix_fcfa=10000)
        call_command("charge_carte", verbosity=0)
        self.assertFalse(Plat.objects.get(categorie=cat, nom="Poisson braisé").visible)

    def test_page_carte(self):
        reponse = self.client.get(reverse("menu:liste"))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'id="recherche-plat"')
        self.assertContains(reponse, "Ndolé")
        # Les spécialités camerounaises sont la première catégorie.
        self.assertEqual(reponse.context["categories"][0].nom, "Spécialités camerounaises")

    def test_recherche_sans_accent(self):
        reponse = self.client.get(reverse("menu:liste"), {"q": "ndole"})
        self.assertContains(reponse, "Ndolé")
        self.assertNotContains(reponse, "Mozzarella sticks")
        self.assertEqual(reponse.context["nb_resultats"], 1)

    def test_recherche_sans_resultat(self):
        reponse = self.client.get(reverse("menu:liste"), {"q": "pizza hawaïenne"})
        self.assertEqual(reponse.context["nb_resultats"], 0)
        self.assertContains(reponse, "Aucun plat ne correspond")
