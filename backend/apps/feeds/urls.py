from django.urls import path

from apps.feeds.views import NewsFeedView

urlpatterns = [
    path("", NewsFeedView.as_view(), name="news-feed"),
]
