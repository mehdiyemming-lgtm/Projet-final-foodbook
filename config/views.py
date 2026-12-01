from django.db.models import Avg
from django.shortcuts import render

from reservations.models import Avis


def accueil(request):
    avis_publies = (
        Avis.objects.filter(statut=Avis.Statut.PUBLIE)
        .select_related("reservation__utilisateur")
        .order_by("-pk")[:6]
    )
    moyenne_notes = avis_publies.aggregate(moyenne=Avg("note"))["moyenne"]

    return render(
        request,
        "accueil.html",
        {
            "avis_publies": avis_publies,
            "moyenne_notes": moyenne_notes,
        },
    )