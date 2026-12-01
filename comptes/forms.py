from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Utilisateur


class InscriptionForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Adresse e-mail")
    first_name = forms.CharField(required=True, max_length=150, label="Prénom")
    last_name = forms.CharField(required=True, max_length=150, label="Nom")

    class Meta:
        model = Utilisateur
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        utilisateur.email = self.cleaned_data["email"]
        utilisateur.first_name = self.cleaned_data["first_name"]
        utilisateur.last_name = self.cleaned_data["last_name"]
        utilisateur.role = Utilisateur.Role.CLIENT
        if commit:
            utilisateur.save()
        return utilisateur