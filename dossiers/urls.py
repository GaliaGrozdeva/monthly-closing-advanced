from django.urls import path

from .views import (
    DossierCreateView,
    DossierDeleteView,
    DossierDetailView,
    DossierListView,
    DossierUpdateView,
)

app_name = "dossiers"

urlpatterns = [
    path("", DossierListView.as_view(), name="list"),
    path("new/", DossierCreateView.as_view(), name="create"),
    path("<int:pk>/", DossierDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", DossierUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", DossierDeleteView.as_view(), name="delete"),
]
