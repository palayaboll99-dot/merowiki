from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.utils import timezone

from .models import Conversation, Message


class ConversationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.group_name = f"conversation_{self.conversation_id}"

        if not self.user.is_authenticated or not await self.can_access_conversation():
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept("merowiki")

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        body = content.get("body", "")
        if not isinstance(body, str) or not body.strip() or len(body.strip()) > 2000:
            await self.send_json({"type": "error", "message": "Message must be 1-2000 characters."})
            return

        message = await self.save_message(body.strip())
        await self.channel_layer.group_send(
            self.group_name,
            {"type": "chat.message", "message": message},
        )

    async def chat_message(self, event):
        await self.send_json({"type": "message", "message": event["message"]})

    @database_sync_to_async
    def can_access_conversation(self):
        return Conversation.objects.filter(pk=self.conversation_id).filter(
            self.participant_query()
        ).exists()

    def participant_query(self):
        from django.db.models import Q

        return Q(client=self.user) | Q(professional__email__iexact=self.user.email)

    @database_sync_to_async
    def save_message(self, body):
        conversation = Conversation.objects.select_related("professional", "client").get(
            pk=self.conversation_id
        )
        message = Message.objects.create(
            conversation=conversation,
            sender=self.user,
            body=body,
        )
        Conversation.objects.filter(pk=conversation.pk).update(updated_at=timezone.now())
        return {
            "id": message.pk,
            "body": message.body,
            "sender_id": self.user.pk,
            "sender_name": self.user.full_name,
            "sent_at": message.sent_at.isoformat(),
            "read_at": None,
        }
