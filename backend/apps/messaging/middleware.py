from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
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


@database_sync_to_async
def _get_user_from_ticket(ticket: str):
    if not ticket:
        return AnonymousUser()
    cache_key = f"ws_ticket:{ticket}"
    user_id = cache.get(cache_key)
    if not user_id:
        return AnonymousUser()
    cache.delete(cache_key)
    User = get_user_model()
    user = User.objects.filter(pk=user_id, is_active=True).select_related("profile").first()
    return user if user else AnonymousUser()


class JWTAuthMiddleware:
    """Authenticate WebSocket connections using Bearer header or single-use ticket subprotocol."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        token = None
        headers = dict(scope.get("headers", []))
        auth_header = headers.get(b"authorization", b"").decode("utf-8")
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()

        if token:
            scope["user"] = await _get_user_from_token(token)
            return await self.app(scope, receive, send)

        subprotocols = scope.get("subprotocols") or []
        ticket = None
        accepted_proto = None
        for proto in subprotocols:
            if proto.startswith("ticket."):
                ticket = proto.split(".", 1)[1].strip()
            elif not accepted_proto:
                accepted_proto = proto

        if ticket:
            scope["ws_subprotocol"] = accepted_proto or "pulsecircle.v1"
            scope["user"] = await _get_user_from_ticket(ticket)
        else:
            scope["user"] = AnonymousUser()

        return await self.app(scope, receive, send)
