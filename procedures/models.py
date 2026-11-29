from django.db import models
from django.conf import settings

class Procedure(models.Model):
    title = models.CharField(max_length=150)
    instructions = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
    )

    def __str__(self):
        return self.title