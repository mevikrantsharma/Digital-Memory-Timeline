import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "digital_memory_timeline.settings")

application = get_asgi_application()
