from django.urls import path

from apps.search.views import PostSearchView, UserSearchView

urlpatterns = [
    path("users/", UserSearchView.as_view(), name="search-users"),
    path("posts/", PostSearchView.as_view(), name="search-posts"),
]
