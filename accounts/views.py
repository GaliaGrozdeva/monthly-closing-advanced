from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import FormView

from .models import Profile


class RegisterView(FormView):
    form_class = UserCreationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("login")

    @transaction.atomic
    def form_valid(self, form):
        user = form.save()
        Profile.objects.create(user=user)
        group, _ = Group.objects.get_or_create(name="Клиент")
        user.groups.add(group)
        return super().form_valid(form)