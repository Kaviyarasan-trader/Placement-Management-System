from django.contrib.auth import get_user_model

User = get_user_model()


class EmailBackend:
    def authenticate(self, request, username=None, password=None, **kwargs):
        email = username or kwargs.get('email')
        if email is None:
            return None
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            try:
                from students.models import Student
                student = Student.objects.get(register_number__iexact=email)
                user = student.user
            except (Student.DoesNotExist, ImportError):
                # Demo accounts can be logged in with their short username
                # (e.g. demo_superuser) which maps to <username>@demo.invalid.
                try:
                    user = User.objects.get(is_demo=True, email__istartswith=f"{email}@")
                except (User.DoesNotExist, User.MultipleObjectsReturned):
                    return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None

    def user_can_authenticate(self, user):
        return user.is_active and user.is_authenticated

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
