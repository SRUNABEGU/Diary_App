from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailOrUsernameBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        user = super().authenticate(
            request, username=username, password=password, **kwargs
        )
        if user is not None:
            return user

        if username and password and "@" in username:
            user_model = get_user_model()
            try:
                found = user_model.objects.get(email__iexact=username)
            except (user_model.DoesNotExist, user_model.MultipleObjectsReturned):
                return None
            if found.check_password(password) and self.user_can_authenticate(found):
                return found
        return None
