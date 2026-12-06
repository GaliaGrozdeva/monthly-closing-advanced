from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import transaction
from django.shortcuts import redirect, render
from django.tasks import TaskResultStatus
from django.tasks.exceptions import TaskResultDoesNotExist
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import DossierForm, ReportForm
from .models import Dossier, MonthlyReport
from .tasks import build_missing_report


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


class MissingReportView(PermissionRequiredMixin, View):
    permission_required = "dossiers.view_monthlyreport"
    template_name = "dossiers/missing_report.html"

    def get(self, request):
        form = ReportForm(request.GET or None)
        context = {"form": form, "report": None, "rows": [], "total_missing": 0}
        if not request.GET:
            context["saved_periods"] = request.user.monthly_reports.order_by("-year", "-month")
        elif form.is_valid():
            context.update(
                self.saved_report(
                    request.user, form.cleaned_data["year"], form.cleaned_data["month"]
                )
            )
        return render(request, self.template_name, context)

    @transaction.atomic
    def post(self, request):
        form = ReportForm(request.POST)
        if not form.is_valid():
            context = {"form": form, "report": None, "rows": [], "total_missing": 0}
            return render(request, self.template_name, context)
        year, month = form.cleaned_data["year"], form.cleaned_data["month"]
        result = build_missing_report.enqueue(request.user.pk, year, month)
        MonthlyReport.objects.update_or_create(
            requested_by=request.user,
            year=year,
            month=month,
            defaults={"task_id": result.id},
        )
        return redirect(f"{reverse('dossiers:report')}?month={month}&year={year}")

    @staticmethod
    def saved_report(user, year, month):
        saved = MonthlyReport.objects.filter(
            requested_by=user, year=year, month=month
        ).first()
        if saved is None:
            return {}
        status, rows = "pending", []
        try:
            result = build_missing_report.get_result(saved.task_id)
        except TaskResultDoesNotExist:
            status = "failed"
        else:
            if result.status == TaskResultStatus.SUCCESSFUL:
                saved_rows = result.return_value["companies"]
                if any("company_id" not in row for row in saved_rows):
                    status = "outdated"
                else:
                    status = "ready"
                    allowed_ids = set(user.companies.values_list("pk", flat=True))
                    rows = [row for row in saved_rows if row["company_id"] in allowed_ids]
            elif result.status == TaskResultStatus.FAILED:
                status = "failed"
        return {
            "report": {"year": year, "month": month, "status": status},
            "rows": rows,
            "total_missing": sum(len(row["missing"]) for row in rows),
        }
