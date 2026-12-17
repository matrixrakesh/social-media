from django.urls import path

from apps.posts.views import PostDetailView, PostListCreateView, PostShareView

urlpatterns = [
    path("", PostListCreateView.as_view(), name="post-list-create"),
    path("<int:pk>/", PostDetailView.as_view(), name="post-detail"),
    path("<int:pk>/share/", PostShareView.as_view(), name="post-share"),
]
