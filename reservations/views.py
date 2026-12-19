from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden, JsonResponse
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

MESSAGE_TABLE_PRISE = (
    "Désolé, une des tables choisies vient d'être réservée par un autre client. "
    "Les disponibilités ont été mises à jour : veuillez choisir une autre table."
)


def _occupation_par_creneau(date_resa):
    """Pour une date : {id_creneau: [ids des tables déjà prises]}."""
    occupation = {c.pk: [] for c in Creneau.objects.all()}
    for creneau_id, table_id in Affectation.objects.filter(date=date_resa).values_list(
        "creneau_id", "table_id"
    ):
        occupation.setdefault(creneau_id, []).append(table_id)
    return occupation


@login_required
def creer_reservation(request):
    if est_gestionnaire(request.user):
        messages.info(
            request,
            "En tant que gestionnaire, vous ne pouvez pas effectuer de réservation client.",
        )
        return redirect("reservations:gestion")

    if request.method == "POST":
        form = ReservationCreateForm(request.POST, utilisateur=request.user)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.utilisateur = request.user
            reservation.statut = Reservation.Statut.CONFIRMEE
            try:
                # Tout ou rien : si une table est prise entre-temps par un autre
                # client, la contrainte unique de la base refuse l'affectation et
                # la réservation n'est pas créée non plus.
                with transaction.atomic():
                    reservation.save()
                    for table in form.cleaned_data["tables_choisies"]:
                        Affectation.objects.create(reservation=reservation, table=table)
            except IntegrityError:
                form.add_error("tables_choisies", MESSAGE_TABLE_PRISE)
                return _afficher_formulaire_reservation(request, form)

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

    return _afficher_formulaire_reservation(request, form)


def _afficher_formulaire_reservation(request, form):
    aujourd_hui = timezone.localdate()
    tables = TableResto.objects.all()
    tables_cochees = [str(v) for v in (form["tables_choisies"].value() or [])]
    return render(
        request,
        "reservations/creer_reservation.html",
        {
            "form": form,
            "jours": [aujourd_hui + timedelta(days=i) for i in range(6)],
            "creneaux": Creneau.objects.all(),
            "tables_json": [
                {"id": t.pk, "numero": t.numero, "capacite": t.capacite}
                for t in tables
            ],
            "tables_cochees": tables_cochees,
        },
    )


@login_required
def disponibilites(request):
    """Tables déjà prises pour chaque créneau d'une date donnée (JSON)."""
    try:
        date_resa = date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        return JsonResponse({"erreur": "Date invalide."}, status=400)
    occupation = _occupation_par_creneau(date_resa)
    return JsonResponse(
        {
            "date": date_resa.isoformat(),
            "occupees": {str(k): v for k, v in occupation.items()},
        }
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
                try:
                    with transaction.atomic():
                        affectation.save()
                except IntegrityError:
                    messages.error(
                        request,
                        "Cette table est déjà réservée sur ce créneau.",
                    )
                else:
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