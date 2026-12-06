from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.urls import include, path
from django.views.generic import RedirectView, TemplateView

from accounts.views import RegisterView

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="procedures:list")),
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("accounts/register/", RegisterView.as_view(), name="register"),
    path(
        "accounts/profile/",
        login_required(TemplateView.as_view(template_name="accounts/profile.html")),
        name="profile",
    ),
    path("procedures/", include("procedures.urls")),
    path("companies/", include("companies.urls")),
    path("dossiers/", include("dossiers.urls")),
    path("documents/", include("documents.urls")),
]
