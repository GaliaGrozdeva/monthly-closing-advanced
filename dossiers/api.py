from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import IsAuthenticated

from .models import Dossier
from .serializers import DossierStatusSerializer


class DossierStatusView(RetrieveAPIView):
    serializer_class = DossierStatusSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Dossier.objects.filter(company__members=self.request.user).select_related(
            "company"
        )
