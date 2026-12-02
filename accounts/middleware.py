"""Enforces read-only access for demo accounts.

Every account flagged ``is_demo=True`` may browse any page their role permits,
but all state-changing requests are rejected server-side — hiding buttons in
the UI is only a convenience, this middleware is the real enforcement.
"""

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin


class DemoReadOnlyMiddleware(MiddlewareMixin):
    SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

    # POST endpoints a demo user must still be able to reach.
    ALLOWED_POST_PREFIXES = (
        "/accounts/logout/",
    )

    def process_view(self, request, view_func, view_args, view_kwargs):
        user = getattr(request, "user", None)
        if not (
            user
            and user.is_authenticated
            and getattr(user, "is_demo", False)
        ):
            return None

        # Demo accounts never get near the Django admin site.
        if request.path.startswith("/admin/"):
            messages.error(request, "Demo accounts cannot access the admin site.")
            return redirect("dashboard:main")

        if request.method in self.SAFE_METHODS:
            return None

        if any(request.path.startswith(p) for p in self.ALLOWED_POST_PREFIXES):
            return None

        wants_json = (
            request.headers.get("X-Requested-With") == "XMLHttpRequest"
            or "application/json" in (request.content_type or "")
        )
        if wants_json:
            return JsonResponse(
                {"detail": "Demo mode is read-only. This action is not permitted."},
                status=403,
            )

        messages.warning(
            request,
            "Demo mode is read-only — this action was blocked. "
            "Log in with a real account to make changes.",
        )
        return redirect(request.META.get("HTTP_REFERER") or "dashboard:main")
