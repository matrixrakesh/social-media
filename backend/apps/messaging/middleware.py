from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def _get_user_from_token(raw_token: str):
    User = get_user_model()
    try:
        validated = AccessToken(raw_token)
        user_id = validated.get("user_id")
        if not user_id:
            return AnonymousUser()
        user = User.objects.filter(pk=user_id, is_active=True).select_related("profile").first()
        return user if user else AnonymousUser()
    except TokenError:
        return AnonymousUser()


class JWTAuthMiddleware:
    """Authenticate WebSocket connections using Bearer header or ?token= query parameter."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        token = None
        headers = dict(scope.get("headers", []))
        auth_header = headers.get(b"authorization", b"").decode("utf-8")
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()

        if not token:
            query_string = scope.get("query_string", b"").decode("utf-8")
            params = parse_qs(query_string)
            token_list = params.get("token")
            if token_list:
                token = token_list[0].strip()

        scope["user"] = await _get_user_from_token(token) if token else AnonymousUser()
        return await self.app(scope, receive, send)
