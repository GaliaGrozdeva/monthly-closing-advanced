from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import DossierForm
from .models import Dossier


class UserDossierMixin(LoginRequiredMixin):
    model = Dossier

    def get_queryset(self):
        return (
            Dossier.objects.filter(company__members=self.request.user)
            .select_related("company")
            .order_by("-year", "-month", "company__name")
        )


class UserFormMixin(PermissionRequiredMixin):
    form_class = DossierForm
    success_url = reverse_lazy("dossiers:list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class DossierListView(UserDossierMixin, ListView):
    pass


class DossierDetailView(UserDossierMixin, DetailView):
    pass


class DossierCreateView(UserFormMixin, UserDossierMixin, CreateView):
    permission_required = "dossiers.add_dossier"


class DossierUpdateView(UserFormMixin, UserDossierMixin, UpdateView):
    permission_required = "dossiers.change_dossier"


class DossierDeleteView(UserDossierMixin, PermissionRequiredMixin, DeleteView):
    permission_required = "dossiers.delete_dossier"
    success_url = reverse_lazy("dossiers:list")
