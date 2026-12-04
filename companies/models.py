from django.db import models


class Company(models.Model):
    name = models.CharField(max_length=255)
    eik = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return f"{self.name} ({self.eik})"
