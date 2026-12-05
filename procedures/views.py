import re

from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Q
from django.db.models.functions import Length
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .models import Procedure


class ProcedureListView(ListView):
    model = Procedure

    def get_queryset(self):
        q = self.request.GET.get("q", "").strip()
        if not q:
            return Procedure.objects.order_by("-pk")

        escaped = re.escape(q)
        return (
            Procedure.objects.filter(title__iregex=escaped)
            .alias(at_start=Q(title__iregex=f"^{escaped}"))
            .order_by("-at_start", Length("title"), "pk")
        )


class ProcedureDetailView(DetailView):
    model = Procedure


class ProcedureCreateView(PermissionRequiredMixin, CreateView):
    model = Procedure
    fields = ["title", "instructions"]
    permission_required = "procedures.add_procedure"
    success_url = reverse_lazy("procedures:list")

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class ProcedureUpdateView(PermissionRequiredMixin, UpdateView):
    model = Procedure
    fields = ["title", "instructions"]
    permission_required = "procedures.change_procedure"
    success_url = reverse_lazy("procedures:list")

    def get_queryset(self):
        return Procedure.objects.filter(author=self.request.user)


class ProcedureDeleteView(PermissionRequiredMixin, DeleteView):
    model = Procedure
    permission_required = "procedures.delete_procedure"
    success_url = reverse_lazy("procedures:list")

    def get_queryset(self):
        return Procedure.objects.filter(author=self.request.user)
