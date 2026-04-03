import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv


MYSQL_ENV_VARS = (
    "MYSQL_DATABASE",
    "MYSQL_USER",
    "MYSQL_PASSWORD",
    "MYSQL_HOST",
    "MYSQL_PORT",
)

CLOUDINARY_ENV_VARS = (
    "CLOUDINARY_CLOUD_NAME",
    "CLOUDINARY_API_KEY",
    "CLOUDINARY_API_SECRET",
)

REQUIRED_ENV_VARS = MYSQL_ENV_VARS + CLOUDINARY_ENV_VARS


def load_environment(base_dir: Path) -> None:
    load_dotenv(base_dir / ".env")


def collect_runtime_env(env: dict | None = None) -> dict[str, str]:
    source = env or os.environ
    return {name: source.get(name, "").strip() for name in REQUIRED_ENV_VARS}


def build_configuration_error(env: dict[str, str]) -> ImproperlyConfigured | None:
    missing_mysql = [name for name in MYSQL_ENV_VARS if not env.get(name)]
    missing_cloudinary = [name for name in CLOUDINARY_ENV_VARS if not env.get(name)]

    if not missing_mysql and not missing_cloudinary:
        return None

    messages = []
    if missing_mysql:
        messages.append(
            "Missing required MySQL environment variables: "
            + ", ".join(missing_mysql)
        )
    if missing_cloudinary:
        messages.append(
            "Missing required Cloudinary environment variables: "
            + ", ".join(missing_cloudinary)
        )

    return ImproperlyConfigured(" ".join(messages))
