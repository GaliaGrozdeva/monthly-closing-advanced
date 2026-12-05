from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .models import Company


class UserCompanyMixin(LoginRequiredMixin):
    model = Company

    def get_queryset(self):
        return self.request.user.companies.order_by("name")


class CompanyListView(UserCompanyMixin, ListView):
    pass


class CompanyDetailView(UserCompanyMixin, DetailView):
    pass


class CompanyCreateView(PermissionRequiredMixin, CreateView):
    model = Company
    fields = ["name", "eik"]
    permission_required = "companies.add_company"
    success_url = reverse_lazy("companies:list")

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        self.object.members.add(self.request.user)
        return response


class CompanyUpdateView(UserCompanyMixin, PermissionRequiredMixin, UpdateView):
    permission_required = "companies.change_company"
    fields = ["name", "eik"]
    success_url = reverse_lazy("companies:list")


class CompanyDeleteView(UserCompanyMixin, PermissionRequiredMixin, DeleteView):
    permission_required = "companies.delete_company"
    success_url = reverse_lazy("companies:list")
