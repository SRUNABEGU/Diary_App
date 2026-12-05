from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Entry


class AccessTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", "alice@example.com", "pass12345")
        self.bob = User.objects.create_user("bob", "bob@example.com", "pass12345")
        self.entry = Entry.objects.create(
            author=self.alice, title="Секрет Алисы", content="Личный текст"
        )

    def test_guest_redirected_to_login(self):
        url = reverse("entry_list")
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_owner_can_view_entry(self):
        self.client.login(username="alice", password="pass12345")
        response = self.client.get(reverse("entry_detail", args=[self.entry.pk]))
        self.assertEqual(response.status_code, 200)

    def test_other_user_gets_404_on_view(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.get(reverse("entry_detail", args=[self.entry.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_edit(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.post(
            reverse("entry_update", args=[self.entry.pk]),
            {"title": "Взлом", "content": "x"},
        )
        self.assertEqual(response.status_code, 404)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.title, "Секрет Алисы")

    def test_other_user_cannot_delete(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.post(reverse("entry_delete", args=[self.entry.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Entry.objects.filter(pk=self.entry.pk).exists())

    def test_list_shows_only_own_entries(self):
        Entry.objects.create(author=self.bob, title="Запись Боба", content="")
        self.client.login(username="alice", password="pass12345")
        response = self.client.get(reverse("entry_list"))
        self.assertContains(response, "Секрет Алисы")
        self.assertNotContains(response, "Запись Боба")


class CrudTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", "a@example.com", "pass12345")
        self.client.login(username="alice", password="pass12345")

    def test_create_entry(self):
        response = self.client.post(
            reverse("entry_create"), {"title": "Новая", "content": "Текст"}
        )
        entry = Entry.objects.get(title="Новая")
        self.assertEqual(entry.author, self.user)
        self.assertRedirects(response, entry.get_absolute_url())

    def test_update_entry(self):
        entry = Entry.objects.create(author=self.user, title="Старая", content="")
        self.client.post(
            reverse("entry_update", args=[entry.pk]),
            {"title": "Обновлённая", "content": "Текст"},
        )
        entry.refresh_from_db()
        self.assertEqual(entry.title, "Обновлённая")

    def test_delete_entry(self):
        entry = Entry.objects.create(author=self.user, title="Удалить", content="")
        self.client.post(reverse("entry_delete", args=[entry.pk]))
        self.assertFalse(Entry.objects.filter(pk=entry.pk).exists())


class SearchTests(TestCase):
    def setUp(self):
        user = User.objects.create_user("alice", "a@example.com", "pass12345")
        Entry.objects.create(author=user, title="Поездка на море", content="Пляж")
        Entry.objects.create(author=user, title="Работа", content="Отчёт по проекту")
        self.client.login(username="alice", password="pass12345")

    def search(self, query):
        return self.client.get(reverse("entry_list"), {"q": query})

    def test_search_by_title(self):
        response = self.search("море")
        self.assertContains(response, "Поездка на море")
        self.assertNotContains(response, "Работа")

    def test_search_by_content(self):
        response = self.search("отчёт")
        self.assertContains(response, "Работа")
        self.assertNotContains(response, "Поездка на море")

    def test_search_nothing_found(self):
        response = self.search("несуществующее")
        self.assertContains(response, "ничего не найдено")


class AuthTests(TestCase):
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "email": "new@example.com",
                "password1": "Str0ng-pass-123",
                "password2": "Str0ng-pass-123",
            },
        )
        self.assertTrue(User.objects.filter(username="newuser").exists())
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user("alice", "same@example.com", "pass12345")
        response = self.client.post(
            reverse("register"),
            {
                "username": "other",
                "email": "SAME@example.com",
                "password1": "Str0ng-pass-123",
                "password2": "Str0ng-pass-123",
            },
        )
        self.assertFalse(User.objects.filter(username="other").exists())
        self.assertContains(response, "уже существует")

    def test_login_by_username(self):
        User.objects.create_user("alice", "a@example.com", "pass12345")
        ok = self.client.login(username="alice", password="pass12345")
        self.assertTrue(ok)

    def test_login_by_email(self):
        User.objects.create_user("alice", "a@example.com", "pass12345")
        ok = self.client.login(username="a@example.com", password="pass12345")
        self.assertTrue(ok)

    def test_login_wrong_password(self):
        User.objects.create_user("alice", "a@example.com", "pass12345")
        ok = self.client.login(username="a@example.com", password="wrong")
        self.assertFalse(ok)


class ThemeTests(TestCase):
    def test_theme_saved_in_cookie(self):
        response = self.client.post(reverse("set_theme"), {"theme": "dark"})
        self.assertEqual(response.cookies["theme"].value, "dark")

    def test_unknown_theme_is_ignored(self):
        response = self.client.post(reverse("set_theme"), {"theme": "hack"})
        self.assertNotIn("theme", response.cookies)
