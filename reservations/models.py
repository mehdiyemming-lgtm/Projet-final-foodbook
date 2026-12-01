from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q


class Creneau(models.Model):
    heure_debut = models.TimeField(verbose_name="Heure de début")
    heure_fin = models.TimeField(verbose_name="Heure de fin")

    class Meta:
        verbose_name = "Créneau"
        verbose_name_plural = "Créneaux"
        ordering = ["heure_debut"]
        constraints = [
            models.CheckConstraint(
                condition=Q(heure_fin__gt=F("heure_debut")),
                name="creneau_heure_fin_apres_debut",
            )
        ]

    def __str__(self):
        return f"{self.heure_debut.strftime('%H:%M')} - {self.heure_fin.strftime('%H:%M')}"


class TableResto(models.Model):
    numero = models.PositiveIntegerField(unique=True, verbose_name="Numéro de table")
    capacite = models.PositiveIntegerField(verbose_name="Capacité (places)")

    class Meta:
        verbose_name = "Table du restaurant"
        verbose_name_plural = "Tables du restaurant"
        ordering = ["numero"]
        constraints = [
            models.CheckConstraint(
                condition=Q(capacite__gte=1),
                name="table_capacite_min_1",
            )
        ]

    def __str__(self):
        return f"Table {self.numero} ({self.capacite} places)"


class Reservation(models.Model):
    class Statut(models.TextChoices):
        CONFIRMEE = "confirmee", "Confirmée"
        REFUSEE = "refusee", "Refusée"
        ANNULEE = "annulee", "Annulée"
        ABSENTE = "absente", "Absente"

    date = models.DateField(verbose_name="Date de réservation")
    nombre_places = models.PositiveIntegerField(verbose_name="Nombre de places")
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.CONFIRMEE,
        verbose_name="Statut",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True, verbose_name="Date de création"
    )

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reservations",
        verbose_name="Utilisateur",
    )
    creneau = models.ForeignKey(
        Creneau,
        on_delete=models.PROTECT,
        related_name="reservations",
        verbose_name="Créneau",
    )
    tables = models.ManyToManyField(
        TableResto,
        through="Affectation",
        related_name="reservations",
        blank=True,
        verbose_name="Tables affectées",
    )

    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ["-date", "-date_creation"]
        constraints = [
            models.CheckConstraint(
                condition=Q(nombre_places__gte=1),
                name="reservation_places_min_1",
            )
        ]

    def __str__(self):
        return f"Réservation #{self.pk} — {self.utilisateur} ({self.date})"


class Affectation(models.Model):
    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.CASCADE,
        related_name="affectations",
        verbose_name="Réservation",
    )
    table = models.ForeignKey(
        TableResto,
        on_delete=models.PROTECT,
        related_name="affectations",
        verbose_name="Table",
    )

    class Meta:
        verbose_name = "Affectation"
        verbose_name_plural = "Affectations"
        constraints = [
            models.UniqueConstraint(
                fields=["reservation", "table"],
                name="unique_reservation_table",
            )
        ]

    def __str__(self):
        return f"{self.reservation} -> {self.table}"


class Avis(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        PUBLIE = "publie", "Publié"
        REJETE = "rejete", "Rejeté"

    note = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Note",
    )
    commentaire = models.TextField(blank=True, verbose_name="Commentaire")
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.EN_ATTENTE,
        verbose_name="Statut",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True, verbose_name="Date de création"
    )
    reservation = models.OneToOneField(
        Reservation,
        on_delete=models.CASCADE,
        related_name="avis",
        verbose_name="Réservation",
    )

    class Meta:
        verbose_name = "Avis"
        verbose_name_plural = "Avis"
        ordering = ["-date_creation"]
        constraints = [
            models.CheckConstraint(
                condition=Q(note__gte=1) & Q(note__lte=5),
                name="avis_note_entre_1_et_5",
            )
        ]

    def __str__(self):
        return f"Avis ({self.note}/5) — {self.reservation}"