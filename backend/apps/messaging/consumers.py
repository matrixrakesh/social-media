from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from apps.common.exceptions import DomainError
from apps.messaging.serializers import MessageSerializer
from apps.messaging.services import send_message, verify_conversation_access


class ChatConsumer(AsyncJsonWebsocketConsumer):
    """Authenticated 1:1 WebSocket chat consumer persisting messages before broadcast."""

    async def connect(self):
        user = self.scope.get("user")
        self.conversation_id = int(self.scope["url_route"]["kwargs"]["conversation_id"])
        self.group_name = f"conversation_{self.conversation_id}"

        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        has_access = await self._check_access(user.id, self.conversation_id)
        if not has_access:
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept(subprotocol=self.scope.get("ws_subprotocol"))

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        msg_type = content.get("type")
        if msg_type != "message.send":
            await self.send_json({"type": "error", "detail": "Unsupported WebSocket event type."})
            return

        body = content.get("body", "")
        client_msg_id = content.get("client_message_id")
        try:
            payload = await self._persist_message(self.scope["user"], self.conversation_id, body)
        except DomainError as exc:
            await self.send_json({"type": "error", "detail": exc.detail, "code": exc.code})
            return

        event = {"type": "message.created", "message": payload}
        if client_msg_id:
            event["client_message_id"] = client_msg_id

        await self.channel_layer.group_send(
            self.group_name,
            {"type": "chat.message", "event": event},
        )

    async def chat_message(self, event):
        await self.send_json(event["event"])

    @database_sync_to_async
    def _check_access(self, user_id: int, conversation_id: int) -> bool:
        try:
            verify_conversation_access(user_id=user_id, conversation_id=conversation_id)
            return True
        except DomainError:
            return False

    @database_sync_to_async
    def _persist_message(self, sender, conversation_id: int, body: str) -> dict:
        msg = send_message(sender=sender, conversation_id=conversation_id, body=body)
        return MessageSerializer(msg).data
