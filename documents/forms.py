from django import forms
from django.core.exceptions import ValidationError

from .models import DocumentUpload, ExpectedDocument


class ExpectedDocumentForm(forms.ModelForm):
    class Meta:
        model = ExpectedDocument
        fields = ["document_type", "file_format"]
        labels = {"document_type": "Вид документ", "file_format": "Формат"}

    def __init__(self, *args, dossier, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.dossier = dossier

    def clean(self):
        cleaned = super().clean()
        document_type = cleaned.get("document_type")
        file_format = cleaned.get("file_format")
        if document_type and file_format:
            exists = ExpectedDocument.objects.filter(
                dossier=self.instance.dossier,
                document_type=document_type,
                file_format=file_format,
            ).exists()
            if exists:
                raise ValidationError("Този документ вече е добавен в досието.")
        return cleaned


class UploadForm(forms.ModelForm):
    class Meta:
        model = DocumentUpload
        fields = ["file"]
        labels = {"file": "Файл"}

    def __init__(self, *args, expected, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.expected = expected


class ReviewForm(forms.ModelForm):
    class Meta:
        model = DocumentUpload
        fields = ["status", "reason"]
        labels = {"status": "Решение", "reason": "Причина за връщане"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = [
            ("", "Избери решение"),
            (DocumentUpload.Status.ACCEPTED, "Приеми"),
            (DocumentUpload.Status.RETURNED, "Върни"),
        ]
        self.initial["status"] = ""
