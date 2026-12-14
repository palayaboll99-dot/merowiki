"""
ASGI config for mero_wiki project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mero_wiki.settings')

django_application = get_asgi_application()

from core.routing import websocket_urlpatterns
from core.websocket_auth import JwtWebSocketAuthMiddleware

application = ProtocolTypeRouter({
    "http": django_application,
    "websocket": AllowedHostsOriginValidator(
        JwtWebSocketAuthMiddleware(
            URLRouter(websocket_urlpatterns)
        )
    ),
})