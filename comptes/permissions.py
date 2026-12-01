from functools import wraps
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

from .models import Utilisateur


def est_gestionnaire(user):
    return (
        user.is_authenticated
        and getattr(user, "role", None) == Utilisateur.Role.GESTIONNAIRE
    )


def gestionnaire_requis(view_func):
    """Décorateur pour protéger une vue fonctionnelle réservée aux gestionnaires."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("comptes:connexion")
        if not est_gestionnaire(request.user):
            raise PermissionDenied("Accès réservé aux gestionnaires.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


class GestionnaireRequisMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Mixin pour protéger une vue basée sur une classe réservée aux gestionnaires."""
    login_url = "comptes:connexion"

    def test_func(self):
        return est_gestionnaire(self.request.user)