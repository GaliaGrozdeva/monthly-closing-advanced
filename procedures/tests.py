from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import Procedure


class ProcedureSearchTests(TestCase):
    def test_search_ignores_case_in_bulgarian(self):
        User = get_user_model()
        user = User.objects.create_user(username="testuser", password="password123")

        bank = Procedure.objects.create(
            title="Банково извлечение",
            instructions="Стъпки за банково извлечение",
            author=user,
        )
        Procedure.objects.create(
            title="Касов отчет",
            instructions="Стъпки за касов отчет",
            author=user,
        )

        url = reverse("procedures:list")
        for query in ["банково", "БАНКОВО"]:
            with self.subTest(query=query):
                response = self.client.get(url, {"q": query})
                self.assertEqual(list(response.context["object_list"]), [bank])
