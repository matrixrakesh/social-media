from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.models import AuditEvent, ContentReport
from apps.common.permissions import IsModeratorOrAdmin


class ContentReportSerializer(serializers.ModelSerializer):
    reporter_username = serializers.CharField(source="reporter.username", read_only=True)

    class Meta:
        model = ContentReport
        fields = (
            "id",
            "reporter_username",
            "target_type",
            "target_id",
            "reason",
            "status",
            "moderator_note",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "reporter_username", "status", "moderator_note", "created_at", "updated_at")


class ContentReportModerationSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ContentReport.Status.choices)
    moderator_note = serializers.CharField(required=False, allow_blank=True, default="")
    hide_target = serializers.BooleanField(required=False, default=False)


class ApiRootView(APIView):
    """Overview of available PulseCircle API v1 endpoints."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={200: {"type": "object"}})
    def get(self, request):
        return Response(
            {
                "service": "PulseCircle API",
                "version": "v1",
                "docs": "/api/docs/",
                "schema": "/api/schema/",
                "health": "/api/v1/health/",
                "endpoints": {
                    "auth": "/api/v1/auth/",
                    "profiles": "/api/v1/profiles/me/",
                    "friends": "/api/v1/friends/",
                    "posts": "/api/v1/posts/",
                    "feed": "/api/v1/feed/",
                    "conversations": "/api/v1/conversations/",
                    "notifications": "/api/v1/notifications/",
                    "search": "/api/v1/search/users/",
                },
            },
            status=status.HTTP_200_OK,
        )


class HealthCheckView(APIView):
    """Service readiness endpoint verifying PostgreSQL connectivity."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={200: {"type": "object", "properties": {"status": {"type": "string"}, "database": {"type": "string"}}}})
    def get(self, request):
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return Response({"status": "ok", "database": "ok"}, status=status.HTTP_200_OK)


class ContentReportCreateView(generics.CreateAPIView):
    """Allow authenticated users to report abusive posts, comments, or accounts."""

    permission_classes = [IsAuthenticated]
    serializer_class = ContentReportSerializer

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)


class AdminModerationReportListView(generics.ListAPIView):
    """List content reports for staff/moderator review."""

    permission_classes = [IsModeratorOrAdmin]
    serializer_class = ContentReportSerializer
    filterset_fields = ["status", "target_type"]
    queryset = ContentReport.objects.select_related("reporter", "moderator").all()


class AdminModerationReportUpdateView(APIView):
    """Resolve/dismiss a content report and optionally hide offending post/comment."""

    permission_classes = [IsModeratorOrAdmin]

    @extend_schema(request=ContentReportModerationSerializer, responses={200: ContentReportSerializer})
    def patch(self, request, pk):
        from django.apps import apps
        from django.shortcuts import get_object_or_404

        report = get_object_or_404(ContentReport, pk=pk)
        ser = ContentReportModerationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        report.status = ser.validated_data["status"]
        report.moderator = request.user
        report.moderator_note = ser.validated_data["moderator_note"]
        report.save(update_fields=["status", "moderator", "moderator_note", "updated_at"])

        if ser.validated_data.get("hide_target"):
            if report.target_type == ContentReport.TargetType.POST:
                Post = apps.get_model("posts", "Post")
                Post.objects.filter(pk=report.target_id).update(status="hidden")
            elif report.target_type == ContentReport.TargetType.COMMENT:
                Comment = apps.get_model("comments", "Comment")
                Comment.objects.filter(pk=report.target_id).update(is_deleted=True)

        AuditEvent.objects.create(
            actor=request.user,
            action=f"moderation_report_{report.status}",
            target_type=report.target_type,
            target_id=str(report.target_id),
            metadata={"report_id": report.id, "hide_target": ser.validated_data.get("hide_target", False)},
        )
        return Response(ContentReportSerializer(report).data, status=status.HTTP_200_OK)
