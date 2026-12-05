from django.conf import settings
from django.db import models


class Company(models.Model):
    name = models.CharField(max_length=255)
    eik = models.CharField(max_length=20, unique=True)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="companies",
    )

    def __str__(self):
        return f"{self.name} ({self.eik})"
