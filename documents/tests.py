import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from companies.models import Company
from dossiers.models import Dossier

from .models import DocumentType, DocumentUpload, ExpectedDocument

# Create your tests here.

PDF_CONTENT = b"%PDF-1.4 test"


def pdf_file(name="izvlechenie.pdf"):
    return SimpleUploadedFile(name, PDF_CONTENT, content_type="application/pdf")


def xml_file(name="izvlechenie.xml"):
    return SimpleUploadedFile(name, b"<root/>", content_type="text/xml")


def grant(user, *codenames):
    user.user_permissions.add(
        *Permission.objects.filter(
            content_type__app_label="documents", codename__in=codenames
        )
    )


class DocumentFlowTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media_root = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.company = Company.objects.create(name="Фирма 1 ЕООД", eik="000001111")
        cls.other_company = Company.objects.create(name="Фирма 2 ООД", eik="000002222")
        cls.client_user = User.objects.create_user("client", password="x")
        cls.accountant = User.objects.create_user("accountant", password="x")
        cls.stranger = User.objects.create_user("stranger", password="x")
        cls.company.members.add(cls.client_user, cls.accountant)
        cls.other_company.members.add(cls.stranger)
        grant(cls.client_user, "add_documentupload")
        grant(cls.accountant, "add_documentupload", "change_documentupload")
        grant(cls.stranger, "add_documentupload", "change_documentupload")

        cls.dossier = Dossier.objects.create(company=cls.company, year=2026, month=10)
        cls.statement = DocumentType.objects.create(name="Банково извлечение")
        cls.pdf = ExpectedDocument.objects.create(
            dossier=cls.dossier, document_type=cls.statement, file_format="pdf"
        )
        cls.xml = ExpectedDocument.objects.create(
            dossier=cls.dossier, document_type=cls.statement, file_format="xml"
        )

    def upload(self, expected, user, file):
        self.client.force_login(user)
        return self.client.post(reverse("documents:upload", args=[expected.pk]), {"file": file})

    def review(self, upload, user, status, reason=""):
        self.client.force_login(user)
        return self.client.post(
            reverse("documents:review", args=[upload.pk]),
            {"status": status, "reason": reason},
        )

    def test_client_uploads_for_own_company(self):
        response = self.upload(self.pdf, self.client_user, pdf_file())

        self.assertRedirects(
            response,
            reverse("dossiers:detail", args=[self.dossier.pk]),
            fetch_redirect_response=False,
        )
        upload = self.pdf.uploads.get()
        self.assertEqual(upload.status, DocumentUpload.Status.PENDING)
        self.assertEqual(upload.uploaded_by, self.client_user)

    def test_foreign_file_is_denied(self):
        upload = DocumentUpload.objects.create(
            expected=self.pdf, file=pdf_file(), uploaded_by=self.client_user
        )
        download_url = reverse("documents:download", args=[upload.pk])

        self.client.force_login(self.stranger)
        self.assertEqual(self.client.get(download_url).status_code, 404)
        response = self.upload(self.pdf, self.stranger, pdf_file())
        self.assertEqual(response.status_code, 404)

        self.client.logout()
        self.assertEqual(self.client.get(download_url).status_code, 302)

        self.client.force_login(self.client_user)
        response = self.client.get(download_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), PDF_CONTENT)
        response.close()

    def test_xml_still_missing_after_pdf_uploaded(self):
        self.upload(self.pdf, self.client_user, pdf_file())
        self.review(self.pdf.uploads.get(), self.accountant, "accepted")

        self.assertEqual(self.dossier.missing_documents(), ["Банково извлечение · XML"])
        self.assertFalse(self.dossier.is_ready)

    def test_reason_is_required_when_returning(self):
        upload = DocumentUpload.objects.create(
            expected=self.pdf, file=pdf_file(), uploaded_by=self.client_user
        )

        response = self.review(upload, self.accountant, "returned")
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"], "reason", "Посочи причина за връщането."
        )
        upload.refresh_from_db()
        self.assertEqual(upload.status, DocumentUpload.Status.PENDING)

        response = self.review(upload, self.accountant, "returned", "Нечетлив файл")
        self.assertEqual(response.status_code, 302)
        upload.refresh_from_db()
        self.assertEqual(upload.status, DocumentUpload.Status.RETURNED)
        self.assertEqual(upload.reason, "Нечетлив файл")

    def test_history_is_kept_on_reupload(self):
        self.upload(self.pdf, self.client_user, pdf_file())
        first = self.pdf.uploads.get()
        self.review(first, self.accountant, "returned", "Нечетлив файл")

        self.upload(self.pdf, self.client_user, pdf_file())

        self.assertEqual(self.pdf.uploads.count(), 2)
        newest, oldest = self.pdf.uploads.all()
        self.assertEqual(oldest.pk, first.pk)
        self.assertEqual(oldest.status, DocumentUpload.Status.RETURNED)
        self.assertEqual(newest.status, DocumentUpload.Status.PENDING)
        self.assertTrue(oldest.file.storage.exists(oldest.file.name))

    def test_dossier_is_ready_after_last_accepted_document(self):
        pdf_upload = DocumentUpload.objects.create(
            expected=self.pdf, file=pdf_file(), uploaded_by=self.client_user
        )
        xml_upload = DocumentUpload.objects.create(
            expected=self.xml, file=xml_file(), uploaded_by=self.client_user
        )
        self.assertFalse(self.dossier.is_ready)

        self.review(pdf_upload, self.accountant, "accepted")
        self.assertFalse(self.dossier.is_ready)

        self.review(xml_upload, self.accountant, "accepted")
        self.assertTrue(self.dossier.is_ready)
