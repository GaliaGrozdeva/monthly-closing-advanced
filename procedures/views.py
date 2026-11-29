from django.contrib.auth.mixins import PermissionRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView

from .models import Procedure


class ProcedureListView(ListView):
    model = Procedure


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
