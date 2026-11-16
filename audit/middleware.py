import json
import re
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import AuditLog

User = get_user_model()

IGNORED_PATHS = [
    r'^/admin/jsi18n/',
    r'^/static/',
    r'^/media/',
    r'^/favicon\.ico$',
    r'^/health/$',
]


class AuditMiddleware(MiddlewareMixin):
    """
    Middleware to automatically log user actions to the AuditLog model.
    Captures create, update, delete, login, logout actions.
    """

    def process_request(self, request):
        request._audit_start_time = timezone.now()
        request._audit_old_data = None

    def process_view(self, request, view_func, view_args, view_kwargs):
        return None

    def _should_ignore(self, path):
        for pattern in IGNORED_PATHS:
            if re.match(pattern, path):
                return True
        return False

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')

    def _get_user_agent(self, request):
        return request.META.get('HTTP_USER_AGENT', '')

    def _log_auth_action(self, request, action, user=None):
        if user is None:
            user = request.user if hasattr(request, 'user') and request.user.is_authenticated else None

        ip_address = self._get_client_ip(request)
        user_agent = self._get_user_agent(request)

        AuditLog.objects.create(
            user=user,
            action=action,
            model_name='auth.User',
            object_id=str(user.pk) if user else '',
            object_repr=str(user) if user else 'Anonymous',
            ip_address=ip_address,
            user_agent=user_agent,
        )

    def process_response(self, request, response):
        if self._should_ignore(request.path):
            return response

        if not hasattr(request, 'user') or not request.user.is_authenticated:
            return response

        path = request.path
        method = request.method

        if path.endswith('/login/') and method == 'POST':
            if hasattr(request, '_audit_user_after_login'):
                self._log_auth_action(
                    request, 'LOGIN', request._audit_user_after_login
                )

        if path.endswith('/logout/') and method == 'POST':
            self._log_auth_action(request, 'LOGOUT')

        if method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            model_name = self._extract_model_from_path(path)
            if model_name:
                action = self._determine_action(method, response)
                if action:
                    ip_address = self._get_client_ip(request)
                    user_agent = self._get_user_agent(request)

                    object_id = self._extract_object_id(path)
                    old_data = getattr(request, '_audit_old_data', None)
                    new_data = None

                    if method in ('POST', 'PUT', 'PATCH'):
                        try:
                            if hasattr(request, '_audit_new_data'):
                                new_data = request._audit_new_data
                            elif hasattr(request, 'POST') and request.POST:
                                new_data = {
                                    k: v for k, v in request.POST.items()
                                    if k != 'csrfmiddlewaretoken'
                                }
                        except Exception:
                            pass

                    AuditLog.objects.create(
                        user=request.user,
                        action=action,
                        model_name=model_name,
                        object_id=str(object_id),
                        object_repr=f"{method} {path}",
                        old_data=old_data,
                        new_data=new_data,
                        ip_address=ip_address,
                        user_agent=user_agent,
                    )

        return response

    def _extract_model_from_path(self, path):
        parts = path.strip('/').split('/')
        if len(parts) >= 2:
            app_name = parts[0]
            model_part = parts[1] if len(parts) > 1 else ''

            model_mapping = {
                'students': 'students.Student',
                'companies': 'companies.Company',
                'placements': 'placements.Placement',
                'training': 'training.TrainingSession',
                'internships': 'internships.Internship',
                'drives': 'companies.PlacementDrive',
                'documents': 'documents.Document',
                'notifications': 'notifications.Notification',
                'users': 'accounts.User',
                'departments': 'accounts.Department',
            }

            for key, value in model_mapping.items():
                if key in app_name.lower():
                    return value

            return f"{app_name}.{model_part}"
        return None

    def _extract_object_id(self, path):
        parts = path.strip('/').split('/')
        for part in parts:
            if part.isdigit():
                return part
        return ''

    def _determine_action(self, method, response):
        status_code = response.status_code if response else 0

        if status_code >= 400:
            return None

        action_map = {
            'POST': 'CREATE',
            'PUT': 'UPDATE',
            'PATCH': 'UPDATE',
            'DELETE': 'DELETE',
        }
        return action_map.get(method)


class AuditModelMixin:
    """
    Mixin class for models that should have detailed audit logging.
    Use in views when saving models.
    """

    def get_audit_data(self):
        return {
            'model_name': self.__class__.__name__,
            'object_id': str(self.pk),
            'object_repr': str(self),
        }

    def get_changes(self, old_instance=None):
        old_data = {}
        new_data = {}

        if old_instance:
            for field in self._meta.fields:
                old_val = getattr(old_instance, field.name)
                new_val = getattr(self, field.name)
                if old_val != new_val:
                    old_data[field.name] = str(old_val)
                    new_data[field.name] = str(new_val)
        else:
            for field in self._meta.fields:
                new_val = getattr(self, field.name)
                if new_val is not None and new_val != '':
                    new_data[field.name] = str(new_val)

        return old_data, new_data
