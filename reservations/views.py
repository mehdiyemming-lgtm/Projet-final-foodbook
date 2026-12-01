from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from comptes.permissions import est_gestionnaire, gestionnaire_requis

from .forms import (
    AffectationForm,
    AvisForm,
    CreneauForm,
    ReservationCreateForm,
    ReservationStatutForm,
    TableRestoForm,
)
from .models import Affectation, Avis, Creneau, Reservation, TableResto


@login_required
def creer_reservation(request):
    if est_gestionnaire(request.user):
        messages.info(
            request,
            "En tant que gestionnaire, vous ne pouvez pas effectuer de réservation client.",
        )
        return redirect("reservations:gestion")

    if request.method == "POST":
        form = ReservationCreateForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.utilisateur = request.user
            reservation.statut = Reservation.Statut.CONFIRMEE
            reservation.save()

            champs_modifies = []
            prenom = request.POST.get("prenom", "").strip()
            nom = request.POST.get("nom", "").strip()
            if prenom and not request.user.first_name:
                request.user.first_name = prenom
                champs_modifies.append("first_name")
            if nom and not request.user.last_name:
                request.user.last_name = nom
                champs_modifies.append("last_name")
            if champs_modifies:
                request.user.save(update_fields=champs_modifies)

            messages.success(request, "Votre réservation a bien été enregistrée.")
            return redirect("reservations:mes_reservations")
    else:
        form = ReservationCreateForm(
            initial={"date": timezone.localdate(), "nombre_places": 2}
        )

    aujourd_hui = timezone.localdate()
    return render(
        request,
        "reservations/creer_reservation.html",
        {
            "form": form,
            "jours": [aujourd_hui + timedelta(days=i) for i in range(6)],
            "creneaux": Creneau.objects.all(),
        },
    )


@login_required
def mes_reservations(request):
    reservations = (
        request.user.reservations.select_related("creneau")
        .prefetch_related("affectations__table", "avis")
    )
    return render(
        request,
        "reservations/mes_reservations.html",
        {"reservations": reservations},
    )


@login_required
@require_POST
def annuler_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    if reservation.utilisateur != request.user:
        return HttpResponseForbidden("Vous ne pouvez pas modifier cette réservation.")

    if reservation.statut == Reservation.Statut.ANNULEE:
        messages.info(request, "Cette réservation est déjà annulée.")
    else:
        reservation.statut = Reservation.Statut.ANNULEE
        reservation.save(update_fields=["statut"])
        messages.success(request, "La réservation a été annulée.")

    return redirect("reservations:mes_reservations")


@login_required
def laisser_avis(request, reservation_pk):
    reservation = get_object_or_404(Reservation, pk=reservation_pk)
    if reservation.utilisateur != request.user:
        return HttpResponseForbidden("Vous ne pouvez pas noter cette réservation.")

    if hasattr(reservation, "avis"):
        messages.warning(request, "Vous avez déjà laissé un avis pour cette réservation.")
        return redirect("reservations:mes_reservations")

    if request.method == "POST":
        form = AvisForm(request.POST)
        if form.is_valid():
            avis = form.save(commit=False)
            avis.reservation = reservation
            avis.statut = Avis.Statut.EN_ATTENTE
            avis.save()
            messages.success(request, "Merci ! Votre avis est en attente de validation.")
            return redirect("reservations:mes_reservations")
    else:
        form = AvisForm()

    return render(
        request,
        "reservations/laisser_avis.html",
        {"form": form, "reservation": reservation},
    )


@gestionnaire_requis
def gestion_reservations(request):
    reservations = (
        Reservation.objects.select_related("utilisateur", "creneau")
        .prefetch_related("affectations__table", "avis")
    )
    return render(
        request,
        "reservations/gestion_reservations.html",
        {"reservations": reservations},
    )


@gestionnaire_requis
def detail_reservation_gestion(request, pk):
    reservation = get_object_or_404(
        Reservation.objects.select_related("utilisateur", "creneau").prefetch_related(
            "affectations__table"
        ),
        pk=pk,
    )

    statut_form = ReservationStatutForm(instance=reservation)
    affectation_form = AffectationForm(reservation=reservation)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "changer_statut":
            statut_form = ReservationStatutForm(request.POST, instance=reservation)
            if statut_form.is_valid():
                statut_form.save()
                messages.success(request, "Le statut de la réservation a été mis à jour.")
                return redirect("reservations:detail_gestion", pk=reservation.pk)

        elif action == "affecter_table":
            affectation_form = AffectationForm(request.POST, reservation=reservation)
            if affectation_form.is_valid():
                affectation = affectation_form.save(commit=False)
                affectation.reservation = reservation
                affectation.save()
                messages.success(request, "La table a bien été affectée.")
                return redirect("reservations:detail_gestion", pk=reservation.pk)

    total_places_tables = sum(
        aff.table.capacite for aff in reservation.affectations.all()
    )

    return render(
        request,
        "reservations/detail_reservation_gestion.html",
        {
            "reservation": reservation,
            "form_statut": statut_form,
            "form_affectation": affectation_form,
            "affectations": reservation.affectations.all(),
            "capacite_affectee": total_places_tables,
        },
    )


@gestionnaire_requis
@require_POST
def retirer_affectation(request, affectation_pk):
    affectation = get_object_or_404(Affectation, pk=affectation_pk)
    reservation_pk = affectation.reservation_id
    affectation.delete()
    messages.success(request, "L'affectation de table a été retirée.")
    return redirect("reservations:detail_gestion", pk=reservation_pk)


@gestionnaire_requis
def moderation_avis(request):
    avis_liste = Avis.objects.select_related(
        "reservation__utilisateur", "reservation__creneau"
    )

    if request.method == "POST":
        avis = get_object_or_404(Avis, pk=request.POST.get("avis_id"))
        nouveau_statut = request.POST.get("statut")
        choix_valides = {choice[0] for choice in Avis.Statut.choices}
        if nouveau_statut in choix_valides:
            avis.statut = nouveau_statut
            avis.save(update_fields=["statut"])
            messages.success(request, "Le statut de l'avis a été mis à jour.")
        return redirect("reservations:moderation_avis")

    return render(
        request,
        "reservations/moderation_avis.html",
        {"avis_liste": avis_liste, "statuts": Avis.Statut.choices},
    )


@gestionnaire_requis
def gestion_creneaux(request):
    if request.method == "POST":
        form = CreneauForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Le créneau horaire a bien été ajouté.")
            return redirect("reservations:gestion_creneaux")
    else:
        form = CreneauForm()

    creneaux = Creneau.objects.all()
    return render(
        request,
        "reservations/gestion_creneaux.html",
        {"form": form, "creneaux": creneaux},
    )


@gestionnaire_requis
@require_POST
def supprimer_creneau(request, pk):
    creneau = get_object_or_404(Creneau, pk=pk)
    if creneau.reservations.exists():
        messages.error(
            request,
            "Impossible de supprimer ce créneau : des réservations y sont associées.",
        )
        return redirect("reservations:gestion_creneaux")

    creneau.delete()
    messages.success(request, "Le créneau horaire a été supprimé.")
    return redirect("reservations:gestion_creneaux")


@gestionnaire_requis
def gestion_tables(request):
    if request.method == "POST":
        form = TableRestoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "La table a bien été ajoutée.")
            return redirect("reservations:gestion_tables")
    else:
        form = TableRestoForm()

    tables = TableResto.objects.all()
    return render(
        request,
        "reservations/gestion_tables.html",
        {"form": form, "tables": tables},
    )


@gestionnaire_requis
@require_POST
def supprimer_table(request, pk):
    table = get_object_or_404(TableResto, pk=pk)
    if table.affectations.exists():
        messages.error(
            request,
            "Impossible de supprimer cette table : elle est déjà affectée à des réservations.",
        )
        return redirect("reservations:gestion_tables")

    table.delete()
    messages.success(request, "La table a été supprimée.")
    return redirect("reservations:gestion_tables")