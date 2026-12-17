from django.urls import path

from apps.messaging.views import (
    ConversationListCreateView,
    ConversationMessageListCreateView,
)

urlpatterns = [
    path("", ConversationListCreateView.as_view(), name="conversation-list"),
    path("<int:pk>/messages/", ConversationMessageListCreateView.as_view(), name="conversation-messages"),
]
