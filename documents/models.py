from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

# Create your models here.


class DocumentType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_required = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ExpectedDocument(models.Model):
    class FileFormat(models.TextChoices):
        PDF = "pdf", "PDF"
        XML = "xml", "XML"
        XLSX = "xlsx", "XLSX"

    dossier = models.ForeignKey(
        "dossiers.Dossier",
        on_delete=models.CASCADE,
        related_name="expected_documents",
    )
    document_type = models.ForeignKey(
        DocumentType,
        on_delete=models.PROTECT,
        related_name="expected_documents",
    )
    file_format = models.CharField(max_length=10, choices=FileFormat.choices)

    class Meta:
        ordering = ["document_type__name", "file_format"]
        constraints = [
            models.UniqueConstraint(
                fields=["dossier", "document_type", "file_format"],
                name="unique_expected_document_per_dossier",
            ),
        ]

    def __str__(self):
        return f"{self.document_type} ({self.get_file_format_display()}) - {self.dossier}"


def upload_path(instance, filename):
    expected = instance.expected
    return f"dossiers/{expected.dossier_id}/{expected.pk}/{filename}"


class DocumentUpload(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Чака проверка"
        ACCEPTED = "accepted", "Приет"
        RETURNED = "returned", "Върнат"

    expected = models.ForeignKey(
        ExpectedDocument,
        on_delete=models.CASCADE,
        related_name="uploads",
    )
    file = models.FileField(upload_to=upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="document_uploads",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-uploaded_at", "-pk"]

    def clean(self):
        if self.status == self.Status.RETURNED and not self.reason.strip():
            raise ValidationError({"reason": "Посочи причина за връщането."})
        if self.file and self.expected_id:
            extension = self.file.name.rsplit(".", 1)[-1].lower()
            if extension != self.expected.file_format:
                raise ValidationError(
                    {"file": f"Очакваният формат е {self.expected.get_file_format_display()}."}
                )

    def __str__(self):
        return f"{self.expected} - {self.uploaded_at:%d.%m.%Y %H:%M}"
