from django.conf import settings
from django.core.checks import Warning, register


@register()
def runtime_backend_check(app_configs, **kwargs):
    return [
        Warning(
            f"Active database backend: {settings.ACTIVE_DATABASE_ENGINE}",
            hint="Confirm this matches your intended runtime database.",
            id="timeline.W001",
        ),
        Warning(
            f"Active media storage backend: {settings.ACTIVE_MEDIA_BACKEND}",
            hint="Confirm uploads are using the intended storage backend.",
            id="timeline.W002",
        ),
    ]
