from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.role not in roles and request.user.role != 'SUPER_ADMIN':
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('dashboard:main')
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def admin_required(view_func):
    return role_required('SUPER_ADMIN')(view_func)


def placement_officer_required(view_func):
    return role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')(view_func)


def hod_required(view_func):
    return role_required('SUPER_ADMIN', 'HOD', 'PLACEMENT_OFFICER')(view_func)


def student_required(view_func):
    return role_required('STUDENT')(view_func)


def company_hr_required(view_func):
    return role_required('COMPANY_HR')(view_func)
