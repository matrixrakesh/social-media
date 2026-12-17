from django.urls import path

from apps.reactions.views import PostReactionView

urlpatterns = [
    path("posts/<int:post_id>/reaction/", PostReactionView.as_view(), name="post-reaction"),
]
