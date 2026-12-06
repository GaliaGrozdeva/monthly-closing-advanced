from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from companies.models import Company
from documents.models import DocumentUpload


class Dossier(models.Model):
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="dossiers",
    )
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(12),
        ]
    )
    document_types = models.ManyToManyField(
        "documents.DocumentType",
        through="documents.ExpectedDocument",
        related_name="dossiers",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "year", "month"],
                name="unique_company_year_month",
            ),
            models.CheckConstraint(
                condition=models.Q(month__range=(1, 12)),
                name="dossiers_month_1_12",
            ),
        ]

    def __str__(self):
        return f"{self.company.name} - {self.year}/{self.month:02d}"

    def required_expected_documents(self):
        return [
            item
            for item in self.expected_documents.all()
            if item.document_type.is_required
        ]

    @staticmethod
    def latest_status(item):
        uploads = list(item.uploads.all())
        return uploads[0].status if uploads else None

    def missing_documents(self):
        return [
            f"{item.document_type} · {item.file_format.upper()}"
            for item in self.required_expected_documents()
            if self.latest_status(item) in (None, DocumentUpload.Status.RETURNED)
        ]

    @property
    def is_ready(self):
        items = self.required_expected_documents()
        return bool(items) and all(
            self.latest_status(item) == DocumentUpload.Status.ACCEPTED
            for item in items
        )


class MonthlyReport(models.Model):
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="monthly_reports",
    )
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(12),
        ]
    )
    task_id = models.CharField(max_length=64)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["requested_by", "year", "month"],
                name="unique_report_per_user_period",
            ),
            models.CheckConstraint(
                condition=models.Q(month__range=(1, 12)),
                name="monthlyreport_month_1_12",
            ),
        ]

    def __str__(self):
        return f"{self.requested_by} - {self.year}/{self.month:02d}"
