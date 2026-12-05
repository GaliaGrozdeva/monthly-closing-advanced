from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from companies.models import Company
from .models import Dossier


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
