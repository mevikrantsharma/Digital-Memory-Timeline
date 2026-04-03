import logging

from django.apps import AppConfig
from django.conf import settings


class TimelineConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "timeline"

    def ready(self) -> None:
        import timeline.checks  # noqa: F401

        logger = logging.getLogger(__name__)
        logger.warning(
            "Timeline runtime backends configured: db=%s, media=%s",
            getattr(settings, "ACTIVE_DATABASE_ENGINE", "unknown"),
            getattr(settings, "ACTIVE_MEDIA_BACKEND", "unknown"),
        )
