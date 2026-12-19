from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    Affectation,
    Avis,
    Creneau,
    Reservation,
    TableResto,
    tables_occupees_ids,
)


class ReservationCreateForm(forms.ModelForm):
    creneau = forms.ModelChoiceField(
        queryset=Creneau.objects.all(),
        label="Créneau horaire",
        error_messages={"required": "Veuillez choisir un créneau horaire."},
    )
    tables_choisies = forms.ModelMultipleChoiceField(
        queryset=TableResto.objects.all(),
        label="Table(s)",
        error_messages={
            "required": "Veuillez choisir au moins une table disponible.",
            "invalid_choice": "Une des tables choisies n'existe pas.",
        },
    )

    class Meta:
        model = Reservation
        fields = ("date", "creneau", "nombre_places")
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
        }
        labels = {
            "date": "Date de réservation",
            "nombre_places": "Nombre de places",
        }
        error_messages = {
            "date": {"required": "Veuillez indiquer une date de réservation."},
            "nombre_places": {
                "required": "Veuillez indiquer le nombre de places.",
                "invalid": "Veuillez saisir un nombre entier valide.",
            },
        }

    def clean_date(self):
        date_resa = self.cleaned_data["date"]
        if date_resa < timezone.localdate():
            raise ValidationError("La date de réservation ne peut pas être dans le passé.")
        return date_resa

    def clean_nombre_places(self):
        places = self.cleaned_data["nombre_places"]
        if places < 1:
            raise ValidationError("Le nombre de places doit être supérieur ou égal à 1.")
        return places

    def __init__(self, *args, utilisateur=None, **kwargs):
        self.utilisateur = utilisateur
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        date_resa = cleaned_data.get("date")
        creneau = cleaned_data.get("creneau")
        tables = cleaned_data.get("tables_choisies")
        places = cleaned_data.get("nombre_places")
        if not (date_resa and creneau):
            return cleaned_data

        if self.utilisateur is not None:
            deja = Reservation.objects.filter(
                utilisateur=self.utilisateur, date=date_resa, creneau=creneau
            ).exclude(statut__in=Reservation.STATUTS_LIBERANT_TABLES)
            if deja.exists():
                raise ValidationError(
                    "Vous avez déjà une réservation sur ce créneau pour cette date."
                )

        if tables:
            occupees = tables_occupees_ids(date_resa, creneau)
            prises = [t for t in tables if t.pk in occupees]
            if prises:
                numeros = ", ".join(str(t.numero) for t in prises)
                self.add_error(
                    "tables_choisies",
                    f"Table(s) {numeros} déjà réservée(s) sur ce créneau. "
                    "Veuillez choisir une autre table.",
                )
            elif places and sum(t.capacite for t in tables) < places:
                self.add_error(
                    "tables_choisies",
                    f"Les tables choisies offrent {sum(t.capacite for t in tables)} "
                    f"place(s) pour {places} personne(s). Ajoutez une table.",
                )
        return cleaned_data


class AffectationForm(forms.ModelForm):
       
        class Meta:
            model = Affectation
            fields = ("table",)
            labels = {
            "table": "Table à affecter",
        }
            error_messages = {
            "table": {"required": "Veuillez sélectionner une table."},
        }

        def __init__(self, *args, reservation=None, **kwargs):
            self.reservation = reservation
            super().__init__(*args, **kwargs)
            if reservation is not None:
                # Exclut les tables déjà prises sur ce créneau, par cette réservation
                # ou par une autre.
                self.fields["table"].queryset = TableResto.objects.exclude(
                id__in=tables_occupees_ids(reservation.date, reservation.creneau_id)
            )


class ReservationStatutForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ("statut",)
        labels = {
            "statut": "Nouveau statut",
        }

    def clean(self):
        cleaned_data = super().clean()
        nouveau_statut = cleaned_data.get("statut")
        if self.instance and self.instance.pk and nouveau_statut == Reservation.Statut.CONFIRMEE:
            capacite_totale = sum(
                aff.table.capacite for aff in self.instance.affectations.all()
            )
            if capacite_totale and capacite_totale < self.instance.nombre_places:
                raise ValidationError(
                    "La capacité totale des tables affectées "
                    f"({capacite_totale} places) est inférieure au nombre de places demandé "
                    f"({self.instance.nombre_places})."
                )
        return cleaned_data


class AvisForm(forms.ModelForm):
    class Meta:
        model = Avis
        fields = ("note", "commentaire")
        labels = {
            "note": "Note (de 1 à 5)",
            "commentaire": "Commentaire",
        }
        widgets = {
            "commentaire": forms.Textarea(attrs={"rows": 3}),
        }
        error_messages = {
            "note": {
                "required": "Veuillez attribuer une note entre 1 et 5.",
                "min_value": "La note doit être au moins égale à 1.",
                "max_value": "La note ne peut pas dépasser 5.",
            }
        }



class CreneauForm(forms.ModelForm):
    class Meta:
        model = Creneau
        fields = ("heure_debut", "heure_fin")
        labels = {
            "heure_debut": "Heure de début",
            "heure_fin": "Heure de fin",
        }
        widgets = {
            "heure_debut": forms.TimeInput(attrs={"type": "time"}),
            "heure_fin": forms.TimeInput(attrs={"type": "time"}),
        }
        error_messages = {
            "heure_debut": {"required": "Veuillez indiquer l'heure de début."},
            "heure_fin": {"required": "Veuillez indiquer l'heure de fin."},
        }

    def clean(self):
        cleaned_data = super().clean()
        debut = cleaned_data.get("heure_debut")
        fin = cleaned_data.get("heure_fin")
        if debut and fin and fin <= debut:
            raise ValidationError(
                "L'heure de fin doit être postérieure à l'heure de début."
            )
        return cleaned_data


class TableRestoForm(forms.ModelForm):
    class Meta:
        model = TableResto
        fields = ("numero", "capacite")
        labels = {
            "numero": "Numéro de table",
            "capacite": "Capacité (places)",
        }
        error_messages = {
            "numero": {"required": "Veuillez indiquer un numéro de table."},
            "capacite": {
                "required": "Veuillez indiquer la capacité de la table.",
                "invalid": "Veuillez saisir un nombre entier valide.",
            },
        }

    def clean_capacite(self):
        capacite = self.cleaned_data["capacite"]
        if capacite < 1:
            raise ValidationError("La capacité d'une table doit être d'au moins 1 place.")
        return capacite