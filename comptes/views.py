from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import InscriptionForm
from .models import Utilisateur


def inscription(request):
    if request.user.is_authenticated:
        return redirect("comptes:profil")

    if request.method == "POST":
        form = InscriptionForm(request.POST)
        if form.is_valid():
            utilisateur = form.save()
            login(request, utilisateur)
            messages.success(request, "Votre compte client a bien été créé.")
            return redirect("comptes:profil")
    else:
        form = InscriptionForm()

    return render(request, "comptes/inscription.html", {"form": form})


class ConnexionView(LoginView):
    template_name = "comptes/connexion.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        # Si un paramètre ?next=... est présent dans l'URL, on le respecte en priorité
        redirect_to = self.get_redirect_url()
        if redirect_to:
            return redirect_to

        user = self.request.user
        if getattr(user, "role", None) == Utilisateur.Role.GESTIONNAIRE or user.is_superuser:
            return reverse_lazy("reservations:gestion")

        return reverse_lazy("accueil")


class DeconnexionView(LogoutView):
    next_page = reverse_lazy("comptes:connexion")


@login_required
def profil(request):
    return render(request, "comptes/profil.html", {"utilisateur": request.user})