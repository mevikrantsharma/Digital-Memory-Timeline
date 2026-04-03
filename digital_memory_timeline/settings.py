import os
from pathlib import Path

from .config import build_configuration_error, collect_runtime_env, load_environment


BASE_DIR = Path(__file__).resolve().parent.parent
load_environment(BASE_DIR)

SECRET_KEY = "django-insecure-change-me-for-production"
DEBUG = True
ALLOWED_HOSTS: list[str] = []

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "cloudinary",
    "cloudinary_storage",
    "timeline",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "digital_memory_timeline.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "digital_memory_timeline.wsgi.application"
ASGI_APPLICATION = "digital_memory_timeline.asgi.application"

runtime_env = collect_runtime_env()
configuration_error = build_configuration_error(runtime_env)

if configuration_error:
    raise configuration_error

MYSQL_DATABASE = runtime_env.get("MYSQL_DATABASE", "")
MYSQL_USER = runtime_env.get("MYSQL_USER", "")
MYSQL_PASSWORD = runtime_env.get("MYSQL_PASSWORD", "")
MYSQL_HOST = runtime_env.get("MYSQL_HOST", "")
MYSQL_PORT = runtime_env.get("MYSQL_PORT", "")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": MYSQL_DATABASE,
        "USER": MYSQL_USER,
        "PASSWORD": MYSQL_PASSWORD,
        "HOST": MYSQL_HOST,
        "PORT": MYSQL_PORT,
        "OPTIONS": {
            "charset": "utf8mb4",
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Calcutta"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

CLOUDINARY_STORAGE = {
    "CLOUD_NAME": runtime_env.get("CLOUDINARY_CLOUD_NAME", ""),
    "API_KEY": runtime_env.get("CLOUDINARY_API_KEY", ""),
    "API_SECRET": runtime_env.get("CLOUDINARY_API_SECRET", ""),
    "SECURE": True,
    "PREFIX": "",
}

STORAGES["default"] = {
    "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
}
MEDIA_URL = "/media/"

MEDIA_ROOT = BASE_DIR / "media"
USE_MYSQL = DATABASES["default"]["ENGINE"] == "django.db.backends.mysql"
USE_CLOUDINARY = (
    STORAGES["default"]["BACKEND"] == "cloudinary_storage.storage.MediaCloudinaryStorage"
)
ACTIVE_DATABASE_ENGINE = DATABASES["default"]["ENGINE"]
ACTIVE_MEDIA_BACKEND = STORAGES["default"]["BACKEND"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "timeline.User"

LOGIN_REDIRECT_URL = "timeline:dashboard"
LOGOUT_REDIRECT_URL = "login"
