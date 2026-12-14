from asgiref.sync import sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken


@sync_to_async
def get_user_for_token(raw_token):
    try:
        token = AccessToken(raw_token)
        return get_user_model().objects.get(
            pk=token[api_settings.USER_ID_CLAIM],
            is_active=True,
        )
    except (TokenError, KeyError, TypeError, ValueError, get_user_model().DoesNotExist):
        return AnonymousUser()


class JwtWebSocketAuthMiddleware(BaseMiddleware):
    async def __call__(self, scope, receive, send):
        scope = dict(scope)
        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode("latin1")
        raw_token = ""

        if authorization.lower().startswith("bearer "):
            raw_token = authorization[7:].strip()
        else:
            for protocol in scope.get("subprotocols", []):
                if protocol.startswith("jwt."):
                    raw_token = protocol[4:]
                    break

        scope["user"] = await get_user_for_token(raw_token) if raw_token else AnonymousUser()
        return await super().__call__(scope, receive, send)
