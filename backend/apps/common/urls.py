from django.urls import path

from apps.common.views import (
    AdminModerationReportListView,
    AdminModerationReportUpdateView,
    ContentReportCreateView,
)

urlpatterns = [
    path("reports/", ContentReportCreateView.as_view(), name="content-report-create"),
    path("admin/reports/", AdminModerationReportListView.as_view(), name="admin-report-list"),
    path("admin/reports/<int:pk>/", AdminModerationReportUpdateView.as_view(), name="admin-report-update"),
]
