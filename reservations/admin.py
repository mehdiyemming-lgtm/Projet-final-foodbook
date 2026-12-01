from django.contrib import admin

from .models import Affectation, Avis, Creneau, Reservation, TableResto


class AffectationInline(admin.TabularInline):
    model = Affectation
    extra = 1
    autocomplete_fields = ("table",)


@admin.register(Creneau)
class CreneauAdmin(admin.ModelAdmin):
    list_display = ("heure_debut", "heure_fin")
    ordering = ("heure_debut",)


@admin.register(TableResto)
class TableRestoAdmin(admin.ModelAdmin):
    list_display = ("numero", "capacite")
    search_fields = ("numero",)
    ordering = ("numero",)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("id", "utilisateur", "date", "creneau", "nombre_places", "statut", "date_creation")
    list_filter = ("statut", "date", "creneau")
    search_fields = ("utilisateur__username", "utilisateur__email")
    date_hierarchy = "date"
    inlines = [AffectationInline]


@admin.register(Affectation)
class AffectationAdmin(admin.ModelAdmin):
    list_display = ("reservation", "table")
    list_filter = ("table",)
    search_fields = ("reservation__utilisateur__username", "table__numero")


@admin.register(Avis)
class AvisAdmin(admin.ModelAdmin):
    list_display = ("reservation", "note", "statut", "date_creation")
    list_filter = ("statut", "note")
    search_fields = ("commentaire", "reservation__utilisateur__username")
    list_editable = ("statut",)