from django.urls import path

from .views import (
    DocumentDownloadView,
    DocumentReviewView,
    DocumentUploadView,
    ExpectedDocumentCreateView,
)

app_name = "documents"

urlpatterns = [
    path("dossiers/<int:pk>/expected/new/", ExpectedDocumentCreateView.as_view(), name="expected-create"),
    path("expected/<int:pk>/upload/", DocumentUploadView.as_view(), name="upload"),
    path("uploads/<int:pk>/download/", DocumentDownloadView.as_view(), name="download"),
    path("uploads/<int:pk>/review/", DocumentReviewView.as_view(), name="review"),
]
