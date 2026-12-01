from django.db import models


class Categorie(models.Model):
    nom = models.CharField(max_length=100, unique=True, verbose_name="Nom")

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Plat(models.Model):
    nom = models.CharField(max_length=150, verbose_name="Nom")
    description = models.TextField(blank=True, verbose_name="Description")
    prix_fcfa = models.PositiveIntegerField(verbose_name="Prix (FCFA)")
    visible = models.BooleanField(default=True, verbose_name="Visible")
    categorie = models.ForeignKey(
        Categorie,
        on_delete=models.PROTECT,
        related_name="plats",
        verbose_name="Catégorie",
    )

    class Meta:
        verbose_name = "Plat"
        verbose_name_plural = "Plats"
        ordering = ["categorie", "nom"]

    def __str__(self):
        return f"{self.nom} ({self.prix_fcfa} FCFA)"


class Photo(models.Model):
    image = models.ImageField(upload_to="photos/", verbose_name="Image")
    legende = models.CharField(max_length=200, blank=True, verbose_name="Légende")
    plat = models.ForeignKey(
        Plat,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="photos",
        verbose_name="Plat",
    )

    class Meta:
        verbose_name = "Photo"
        verbose_name_plural = "Photos"

    def __str__(self):
        return self.legende or f"Photo #{self.pk}"