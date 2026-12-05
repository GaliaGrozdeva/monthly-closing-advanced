from django import forms

from .models import Dossier


class DossierForm(forms.ModelForm):
    class Meta:
        model = Dossier
        fields = ["company", "month", "year"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        company_field = self.fields["company"]
        if user is not None and user.is_authenticated:
            company_field.queryset = user.companies.order_by("name")
        else:
            company_field.queryset = company_field.queryset.none()
