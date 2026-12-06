from django.urls import path

from .api import DossierStatusView
from .views import (
    DossierCreateView,
    DossierDeleteView,
    DossierDetailView,
    DossierListView,
    DossierUpdateView,
    MissingReportView,
)

app_name = "dossiers"

urlpatterns = [
    path("", DossierListView.as_view(), name="list"),
    path("new/", DossierCreateView.as_view(), name="create"),
    path("<int:pk>/", DossierDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", DossierUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", DossierDeleteView.as_view(), name="delete"),
    path("report/", MissingReportView.as_view(), name="report"),
    path("api/<int:pk>/status/", DossierStatusView.as_view(), name="api-status"),
]
