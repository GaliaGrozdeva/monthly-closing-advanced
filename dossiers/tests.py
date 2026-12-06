from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from companies.models import Company
from documents.models import DocumentType, DocumentUpload, ExpectedDocument
from .models import Dossier, MonthlyReport
from .tasks import build_missing_report


class DossierModelTests(TestCase):
    def test_same_month_allowed_for_different_companies(self):
        company_one = Company.objects.create(name="Фирма 1 ЕООД", eik="000001111")
        company_two = Company.objects.create(name="Фирма 2 ООД", eik="000002222")

        Dossier.objects.create(company=company_one, year=2026, month=10)
        Dossier.objects.create(company=company_two, year=2026, month=10)

        self.assertEqual(Dossier.objects.count(), 2)

    def test_duplicate_month_rejected_for_same_company(self):
        company = Company.objects.create(name="Фирма 1 ЕООД", eik="000001111")
        Dossier.objects.create(company=company, year=2026, month=10)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Dossier.objects.create(company=company, year=2026, month=10)

        self.assertEqual(Dossier.objects.count(), 1)

    def test_month_boundaries_validation(self):
        company = Company.objects.create(name="Фирма 1 ЕООД", eik="000001111")

        for valid_month in (1, 12):
            dossier = Dossier(company=company, year=2026, month=valid_month)
            dossier.full_clean()

        for invalid_month in (0, 13):
            dossier = Dossier(company=company, year=2026, month=invalid_month)
            with self.assertRaises(ValidationError):
                dossier.full_clean()


class DossierStatusAndReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.company = Company.objects.create(name="Алфа ЕООД", eik="000003333")
        cls.other_company = Company.objects.create(name="Делта ООД", eik="000004444")
        cls.user = User.objects.create_user("user", password="x")
        cls.stranger = User.objects.create_user("stranger", password="x")
        cls.company.members.add(cls.user)
        cls.other_company.members.add(cls.stranger)
        cls.bank = DocumentType.objects.create(name="Банково извлечение")
        cls.invoices = DocumentType.objects.create(name="Фактури")
        cls.optional = DocumentType.objects.create(name="Отчети", is_required=False)

    def expect(self, dossier, document_type, file_format, status=None):
        expected = ExpectedDocument.objects.create(
            dossier=dossier, document_type=document_type, file_format=file_format
        )
        if status:
            DocumentUpload.objects.create(
                expected=expected, file=f"dossiers/test.{file_format}", status=status
            )
        return expected

    def test_site_and_api_show_same_readiness(self):
        dossier = Dossier.objects.create(company=self.company, year=2026, month=10)
        self.expect(dossier, self.bank, "pdf", DocumentUpload.Status.ACCEPTED)
        self.client.force_login(self.user)
        page_url = reverse("dossiers:detail", args=[dossier.pk])
        api_url = reverse("dossiers:api-status", args=[dossier.pk])

        self.assertContains(self.client.get(page_url), "<dd>Готово</dd>")
        data = self.client.get(api_url).json()
        self.assertTrue(data["is_ready"])
        self.assertEqual(data["missing"], [])
        self.assertEqual(data["company"], "Алфа ЕООД")
        self.assertEqual(data["eik"], "000003333")
        self.assertEqual((data["year"], data["month"]), (2026, 10))

        self.expect(dossier, self.bank, "xml")
        self.assertContains(self.client.get(page_url), "<dd>Неприключено</dd>")
        data = self.client.get(api_url).json()
        self.assertFalse(data["is_ready"])
        self.assertEqual(data["missing"], ["Банково извлечение · XML"])

    def test_foreign_dossier_status_is_denied(self):
        dossier = Dossier.objects.create(company=self.other_company, year=2026, month=10)
        url = reverse("dossiers:api-status", args=[dossier.pk])

        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.stranger)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_report_request_returns_immediately(self):
        self.user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="dossiers", codename="view_monthlyreport"
            )
        )
        self.client.force_login(self.user)
        report_url = reverse("dossiers:report")

        response = self.client.post(report_url, {"month": 10, "year": 2026})

        self.assertRedirects(
            response, f"{report_url}?month=10&year=2026", fetch_redirect_response=False
        )
        saved = MonthlyReport.objects.get(requested_by=self.user, year=2026, month=10)
        self.assertTrue(saved.task_id)
        page = self.client.get(f"{report_url}?month=10&year=2026")
        self.assertContains(page, "Справката се подготвя")

    def test_report_lists_exact_missing_and_total(self):
        beta = Company.objects.create(name="Бета ООД", eik="000005555")
        gama = Company.objects.create(name="Гама ООД", eik="000006666")
        beta.members.add(self.user)
        gama.members.add(self.user)
        status = DocumentUpload.Status

        alpha_dossier = Dossier.objects.create(company=self.company, year=2026, month=10)
        self.expect(alpha_dossier, self.bank, "pdf", status.ACCEPTED)
        self.expect(alpha_dossier, self.bank, "xml", status.RETURNED)
        self.expect(alpha_dossier, self.invoices, "pdf")

        beta_dossier = Dossier.objects.create(company=beta, year=2026, month=10)
        self.expect(beta_dossier, self.bank, "pdf", status.PENDING)
        self.expect(beta_dossier, self.invoices, "pdf")
        self.expect(beta_dossier, self.optional, "pdf")

        other_month = Dossier.objects.create(company=gama, year=2026, month=9)
        self.expect(other_month, self.invoices, "pdf")
        foreign = Dossier.objects.create(company=self.other_company, year=2026, month=10)
        self.expect(foreign, self.invoices, "pdf")

        result = build_missing_report.func(self.user.pk, 2026, 10)

        self.assertEqual(result["total_missing"], 3)
        self.assertEqual(
            result["companies"],
            [
                {
                    "company_id": self.company.pk,
                    "company_name": "Алфа ЕООД",
                    "eik": "000003333",
                    "missing": ["Банково извлечение · XML", "Фактури · PDF"],
                },
                {
                    "company_id": beta.pk,
                    "company_name": "Бета ООД",
                    "eik": "000005555",
                    "missing": ["Фактури · PDF"],
                },
            ],
        )
