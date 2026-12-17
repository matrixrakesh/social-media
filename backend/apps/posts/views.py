from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.exceptions import DomainError, DomainPermissionError
from apps.common.throttling import WriteRateThrottle
from apps.posts.models import Post
from apps.posts.serializers import (
    PostCreateSerializer,
    PostSerializer,
    PostShareSerializer,
    PostUpdateSerializer,
)
from apps.posts.services import create_post, share_post, visible_posts_queryset


class PostListCreateView(generics.ListCreateAPIView):
    """List authorized visible posts or publish a new post with optional media attachments."""

    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    filterset_fields = ["author_id", "audience"]

    def get_throttles(self):
        if self.request.method == "POST":
            return [WriteRateThrottle()]
        return []

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PostCreateSerializer
        return PostSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Post.objects.none()
        return visible_posts_queryset(self.request.user)

    @extend_schema(request=PostCreateSerializer, responses={201: PostSerializer})
    def create(self, request, *args, **kwargs):
        serializer = PostCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        media_files = request.FILES.getlist("media")
        try:
            post = create_post(
                author=request.user,
                body=serializer.validated_data.get("body", ""),
                audience=serializer.validated_data.get("audience"),
                media_files=media_files,
            )
        except (DomainError, DjangoValidationError) as exc:
            msg = exc.detail if isinstance(exc, DomainError) else "; ".join(exc.messages)
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PostSerializer(post, context={"request": request}).data, status=status.HTTP_201_CREATED)


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve any visible post, or update/soft-delete an authored post."""

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return PostUpdateSerializer
        return PostSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Post.objects.none()
        return visible_posts_queryset(self.request.user)

    def _require_author(self, obj: Post):
        if obj.author_id != self.request.user.id:
            return Response(
                {"detail": "You can only modify your own posts.", "code": "permission_denied"},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        denied = self._require_author(instance)
        if denied:
            return denied
        ser = PostUpdateSerializer(instance, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        refreshed = visible_posts_queryset(request.user).get(pk=instance.pk)
        return Response(PostSerializer(refreshed, context={"request": request}).data)

    def destroy(self, request, *args, **kwargs):
        instance = get_object_or_404(self.get_queryset(), pk=kwargs["pk"])
        denied = self._require_author(instance)
        if denied:
            return denied
        instance.status = Post.Status.DELETED
        instance.save(update_fields=["status", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class PostShareView(APIView):
    """Share an eligible visible post with original author attribution."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [WriteRateThrottle]

    @extend_schema(request=PostShareSerializer, responses={201: PostSerializer})
    def post(self, request, pk: int):
        serializer = PostShareSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shared = share_post(
                sharer=request.user,
                original_post_id=pk,
                caption=serializer.validated_data["caption"],
                audience=serializer.validated_data["audience"],
            )
        except DomainPermissionError as exc:
            return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_404_NOT_FOUND)
        return Response(PostSerializer(shared, context={"request": request}).data, status=status.HTTP_201_CREATED)
