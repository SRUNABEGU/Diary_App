from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from .models import Entry
import base64
import io
import uuid

from django.core.files.base import ContentFile
from PIL import Image

from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)

class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class RegisterForm(BootstrapMixin, UserCreationForm):
    email = forms.EmailField(label="Email", required=True)

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email


class EntryForm(BootstrapMixin, forms.ModelForm):
    # Сюда JavaScript кладёт рисунок в виде текста (data URL)
    drawing_data = forms.CharField(required=False, widget=forms.HiddenInput)
    # Флаг «удалить существующий рисунок»
    remove_drawing = forms.BooleanField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Entry
        fields = ("title", "content")
        widgets = {
            "content": forms.Textarea(attrs={"class": "paper-text", "rows": 1}),
        }

    def clean_drawing_data(self):
        data = self.cleaned_data.get("drawing_data")
        if not data:
            return None

        prefix = "data:image/png;base64,"
        if not data.startswith(prefix):
            raise forms.ValidationError("Некорректный формат рисунка.")

        try:
            raw = base64.b64decode(data[len(prefix):], validate=True)
            Image.open(io.BytesIO(raw)).verify()  # это точно картинка?
        except Exception:
            raise forms.ValidationError("Не удалось прочитать рисунок.")

        if len(raw) > 5 * 1024 * 1024:
            raise forms.ValidationError("Рисунок слишком большой.")
        return raw

    def save(self, commit=True):
        entry = super().save(commit=False)
        raw = self.cleaned_data.get("drawing_data")

        if raw:
            name = f"{uuid.uuid4().hex}.png"
            entry.handwritten.save(name, ContentFile(raw), save=False)
        elif self.cleaned_data.get("remove_drawing"):
            entry.handwritten = None

        if commit:
            entry.save()
        return entry


class LoginForm(BootstrapMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Имя пользователя или email"


class ResetForm(BootstrapMixin, PasswordResetForm):
    pass


class NewPasswordForm(BootstrapMixin, SetPasswordForm):
    pass
