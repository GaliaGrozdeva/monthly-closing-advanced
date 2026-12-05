from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Company


class CompanyModelTests(TestCase):
    def test_duplicate_eik_is_rejected(self):
        Company.objects.create(name="Тест 1 фирма ЕООД", eik="000001234")

        with self.assertRaises(IntegrityError), transaction.atomic():
            Company.objects.create(name="Тест 2 фирма ООД", eik="000001234")

        self.assertEqual(Company.objects.count(), 1)
