from django.urls import path
from .views import (
    ProcedureListView,
    ProcedureDetailView,
    ProcedureCreateView,
    ProcedureUpdateView,
    ProcedureDeleteView,
)

app_name = "procedures"

urlpatterns = [
    path("", ProcedureListView.as_view(), name="list"),
    path("new/", ProcedureCreateView.as_view(), name="create"),
    path("<int:pk>/", ProcedureDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", ProcedureUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", ProcedureDeleteView.as_view(), name="delete"),
]
