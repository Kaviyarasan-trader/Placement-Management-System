from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path

from common import views as common_views
from common.media_views import protected_media
from common.views import health_check


def root_redirect(request):
    if request.user.is_authenticated:
        return redirect("dashboard:main")
    return redirect("accounts:login")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health"),
    path("", root_redirect, name="root"),
    path("accounts/", include("accounts.urls")),
    path("academics/", include("academics.urls")),
    path("students/", include("students.urls")),
    path("staff/", include("staff.urls")),
    path("companies/", include("companies.urls")),
    path("placements/", include("placements.urls")),
    path("training/", include("training.urls")),
    path("internships/", include("internships.urls")),
    path("interviews/", include("interviews.urls")),
    path("resumes/", include("resumes.urls")),
    path("notifications/", include("notifications.urls")),
    path("reports/", include("reports.urls")),
    path("analytics/", include("analytics.urls")),
    path("documents/", include("documents.urls")),
    path("audit/", include("audit.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("search/", common_views.global_search, name="global_search"),
    # Protected media. Do not add a static /media/ mapping on PythonAnywhere.
    path("media/<path:path>", protected_media, name="protected_media"),
]
