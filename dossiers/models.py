from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from companies.models import Company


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
