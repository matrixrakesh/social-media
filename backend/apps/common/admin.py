from django.contrib import admin

from apps.common.models import AuditEvent, ContentReport


@admin.register(ContentReport)
class ContentReportAdmin(admin.ModelAdmin):
    list_display = ("id", "target_type", "target_id", "reporter", "status", "moderator", "created_at")
    list_filter = ("status", "target_type")
    search_fields = ("reason", "reporter__email", "reporter__username")


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "actor", "target_type", "target_id")
    list_filter = ("action", "target_type")
    readonly_fields = ("created_at", "actor", "action", "target_type", "target_id", "metadata")
