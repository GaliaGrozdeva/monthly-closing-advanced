import os
from functools import cached_property

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, UpdateView

from dossiers.models import Dossier

from .forms import ExpectedDocumentForm, ReviewForm, UploadForm
from .models import DocumentUpload, ExpectedDocument

def dossier_detail_url(dossier_id):
    return reverse("dossiers:detail", args=[dossier_id])


class ExpectedDocumentCreateView(PermissionRequiredMixin, CreateView):
    model = ExpectedDocument
    form_class = ExpectedDocumentForm
    permission_required = "documents.add_expecteddocument"

    @cached_property
    def dossier(self):
        return get_object_or_404(
            Dossier.objects.filter(company__members=self.request.user).select_related("company"),
            pk=self.kwargs["pk"],
        )

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["dossier"] = self.dossier
        return kwargs

    def get_context_data(self, **kwargs):
        return super().get_context_data(dossier=self.dossier, **kwargs)

    def get_success_url(self):
        return dossier_detail_url(self.dossier.pk)


class DocumentUploadView(PermissionRequiredMixin, CreateView):
    model = DocumentUpload
    form_class = UploadForm
    template_name = "documents/document_form.html"
    permission_required = "documents.add_documentupload"

    @cached_property
    def expected(self):
        return get_object_or_404(
            ExpectedDocument.objects.filter(dossier__company__members=self.request.user)
            .select_related("dossier__company", "document_type"),
            pk=self.kwargs["pk"],
        )

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["expected"] = self.expected
        return kwargs

    def get_context_data(self, **kwargs):
        return super().get_context_data(dossier=self.expected.dossier, **kwargs)

    @transaction.atomic
    def form_valid(self, form):
        expected = get_object_or_404(
            ExpectedDocument.objects.select_for_update(),
            pk=self.expected.pk,
            dossier__company__members=self.request.user,
        )
        latest = expected.uploads.first()
        if latest and latest.status != DocumentUpload.Status.RETURNED:
            form.add_error(None, "Вече има подаден файл. Поправка се качва след връщане.")
            return self.form_invalid(form)
        form.instance.uploaded_by = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return dossier_detail_url(self.expected.dossier_id)


class DocumentDownloadView(LoginRequiredMixin, View):
    def get(self, request, pk):
        upload = get_object_or_404(
            DocumentUpload.objects.filter(expected__dossier__company__members=request.user),
            pk=pk,
        )
        try:
            handle = upload.file.open("rb")
        except FileNotFoundError:
            raise Http404("Файлът не е намерен.")
        return FileResponse(
            handle, as_attachment=True, filename=os.path.basename(upload.file.name)
        )


class DocumentReviewView(PermissionRequiredMixin, UpdateView):
    model = DocumentUpload
    form_class = ReviewForm
    template_name_suffix = "_review"
    permission_required = "documents.change_documentupload"

    def get_queryset(self):
        return DocumentUpload.objects.filter(
            expected__dossier__company__members=self.request.user,
            status=DocumentUpload.Status.PENDING,
        ).select_related("expected__dossier__company", "expected__document_type")

    @transaction.atomic
    def form_valid(self, form):
        expected = get_object_or_404(
            ExpectedDocument.objects.select_for_update(),
            pk=self.object.expected_id,
            dossier__company__members=self.request.user,
        )
        latest = expected.uploads.first()
        if not latest or latest.pk != self.object.pk or latest.status != DocumentUpload.Status.PENDING:
            form.add_error(None, "Тази версия вече е обработена или има по-нова версия.")
            return self.form_invalid(form)
        return super().form_valid(form)

    def get_success_url(self):
        return dossier_detail_url(self.object.expected.dossier_id)
