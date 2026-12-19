import unicodedata

from django.db.models import Prefetch
from django.shortcuts import render

from .models import Categorie, Photo, Plat

# Catégories affichées en tête de carte (le reste suit par ordre alphabétique).
CATEGORIES_EN_TETE = ["Spécialités camerounaises"]


def normaliser(texte):
    """Met en minuscules et retire les accents : « Ndolé » -> « ndole »."""
    texte = unicodedata.normalize("NFD", texte or "").lower()
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def liste_menu(request):
    recherche = request.GET.get("q", "").strip()
    recherche_norm = normaliser(recherche)

    plats_visibles = Plat.objects.filter(visible=True).prefetch_related("photos")
    categories = list(
        Categorie.objects.prefetch_related(
            Prefetch("plats", queryset=plats_visibles, to_attr="plats_visibles"),
        )
    )

    # Recherche sans tenir compte des accents ni des majuscules
    # (SQLite ne sait pas le faire seul, et la carte est petite).
    if recherche_norm:
        for c in categories:
            c.plats_visibles = [
                p for p in c.plats_visibles
                if recherche_norm in normaliser(f"{p.nom} {p.description} {c.nom}")
            ]

    categories.sort(
        key=lambda c: (
            CATEGORIES_EN_TETE.index(c.nom) if c.nom in CATEGORIES_EN_TETE else len(CATEGORIES_EN_TETE),
            c.nom,
        )
    )
    nb_resultats = sum(len(c.plats_visibles) for c in categories)

    plats_phares = (
        Plat.objects.filter(visible=True)
        .select_related("categorie")
        .prefetch_related("photos")[:6]
    )
    photos_galerie = Photo.objects.filter(plat__isnull=True)

    return render(
        request,
        "menu/liste_menu.html",
        {
            "categories": categories,
            "plats_phares": plats_phares,
            "photos_galerie": photos_galerie,
            "recherche": recherche,
            "nb_resultats": nb_resultats,
        },
    )
