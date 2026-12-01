from django.contrib import admin

from .models import Categorie, Photo, Plat


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 1
    fields = ("image", "legende")


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nom",)
    search_fields = ("nom",)


@admin.register(Plat)
class PlatAdmin(admin.ModelAdmin):
    list_display = ("nom", "categorie", "prix_fcfa", "visible")
    list_filter = ("categorie", "visible")
    search_fields = ("nom", "description")
    list_editable = ("prix_fcfa", "visible")
    inlines = [PhotoInline]


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ("__str__", "plat", "legende")
    list_filter = ("plat__categorie",)
    search_fields = ("legende", "plat__nom")