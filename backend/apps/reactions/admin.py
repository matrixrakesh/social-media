from django.contrib import admin

from apps.reactions.models import Reaction


@admin.register(Reaction)
class ReactionAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "user", "reaction_type", "updated_at")
    list_filter = ("reaction_type",)
