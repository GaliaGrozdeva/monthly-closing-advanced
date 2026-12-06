from rest_framework import serializers

from .models import Dossier


class DossierStatusSerializer(serializers.ModelSerializer):
    company = serializers.CharField(source="company.name", read_only=True)
    eik = serializers.CharField(source="company.eik", read_only=True)
    is_ready = serializers.BooleanField(read_only=True)
    missing = serializers.ListField(
        child=serializers.CharField(), source="missing_documents", read_only=True
    )

    class Meta:
        model = Dossier
        fields = ["id", "company", "eik", "year", "month", "is_ready", "missing"]
