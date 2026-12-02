from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import EntryForm, RegisterForm
from .models import Entry
from .themes import THEMES


def register(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = RegisterForm()

    return render(request, "registration/register.html", {"form": form})


def home(request):
    if request.user.is_authenticated:
        return redirect("entry_list")
    return render(request, "diary/home.html")


class OwnEntryMixin(LoginRequiredMixin):
    model = Entry

    def get_queryset(self):
        return Entry.objects.filter(author=self.request.user)


class EntryListView(OwnEntryMixin, ListView):
    template_name = "diary/entry_list.html"
    context_object_name = "entries"
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) | Q(content__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        return context


class EntryDetailView(OwnEntryMixin, DetailView):
    template_name = "diary/entry_detail.html"
    context_object_name = "entry"


class EntryCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Entry
    form_class = EntryForm
    template_name = "diary/entry_form.html"
    success_message = "Запись создана"

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class EntryUpdateView(OwnEntryMixin, SuccessMessageMixin, UpdateView):
    form_class = EntryForm
    template_name = "diary/entry_form.html"
    success_message = "Запись обновлена"


class EntryDeleteView(OwnEntryMixin, DeleteView):
    template_name = "diary/entry_confirm_delete.html"
    success_url = reverse_lazy("entry_list")


@require_POST
def set_theme(request):
    next_url = request.POST.get("next", "/")
    if not url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}
    ):
        next_url = "/"

    response = redirect(next_url)
    theme = request.POST.get("theme")
    if theme in THEMES:
        response.set_cookie("theme", theme, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return response
