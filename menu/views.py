from django.db.models import Prefetch
from django.shortcuts import render

from .models import Categorie, Photo, Plat


def liste_menu(request):
    plats_visibles = Plat.objects.filter(visible=True).prefetch_related("photos")
    categories = Categorie.objects.prefetch_related(
        Prefetch("plats", queryset=plats_visibles, to_attr="plats_visibles"),
    )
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
        },
    )