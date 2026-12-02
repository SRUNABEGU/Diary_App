from django.conf import settings
from django.db import models
from django.urls import reverse


class Entry(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="entries",
        verbose_name="Автор",
    )
    title = models.CharField("Заголовок", max_length=200)
    content = models.TextField("Содержимое", blank=True)
    handwritten = models.ImageField(
        "Рукописная заметка",
        upload_to="handwritten/%Y/%m/",
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Запись"
        verbose_name_plural = "Записи"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("entry_detail", kwargs={"pk": self.pk})
