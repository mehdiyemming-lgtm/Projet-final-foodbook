from django.db import models 
from django.contrib.auth.models import AbstractUser


class Utilisateur(AbstractUser):
    class Role(models.TextChoices):
        CLIENT = "client", "Client"
        GESTIONNAIRE = "gestionnaire", "Gestionnaire"

    email = models.EmailField(unique=True, verbose_name="Adresse e-mail")
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
        verbose_name="Rôle",
    )

    def __str__(self):
        nom_complet = self.get_full_name()
        return f"{nom_complet or self.username} ({self.get_role_display()})"
