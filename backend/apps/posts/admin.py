from django.contrib import admin

from apps.posts.models import Post, PostMedia, SharedPost


class PostMediaInline(admin.TabularInline):
    model = PostMedia
    extra = 0


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("id", "author", "audience", "status", "created_at")
    list_filter = ("audience", "status")
    search_fields = ("body", "author__username", "author__email")
    inlines = [PostMediaInline]


@admin.register(SharedPost)
class SharedPostAdmin(admin.ModelAdmin):
    list_display = ("id", "sharer", "original_post", "created_at")
