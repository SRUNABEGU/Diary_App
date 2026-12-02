from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm, NewPasswordForm, ResetForm

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(authentication_form=LoginForm),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("theme/", views.set_theme, name="set_theme"),
    # Восстановление пароля
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(form_class=ResetForm),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(form_class=NewPasswordForm),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("entries/", views.EntryListView.as_view(), name="entry_list"),
    path("entries/new/", views.EntryCreateView.as_view(), name="entry_create"),
    path("entries/<int:pk>/", views.EntryDetailView.as_view(), name="entry_detail"),
    path(
        "entries/<int:pk>/edit/", views.EntryUpdateView.as_view(), name="entry_update"
    ),
    path(
        "entries/<int:pk>/delete/", views.EntryDeleteView.as_view(), name="entry_delete"
    ),
]
