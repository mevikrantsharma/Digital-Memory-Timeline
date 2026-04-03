from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from timeline.views import EmailLoginView, OfflineView, RegisterView, ServiceWorkerView, WebManifestView

urlpatterns = [
    path("manifest.webmanifest", WebManifestView.as_view(), name="manifest"),
    path("service-worker.js", ServiceWorkerView.as_view(), name="service-worker"),
    path("offline/", OfflineView.as_view(), name="offline"),
    path("admin/", admin.site.urls),
    path("accounts/login/", EmailLoginView.as_view(), name="login"),
    path("accounts/register/", RegisterView.as_view(), name="register"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("timeline.urls")),
]

if settings.DEBUG and not getattr(settings, "USE_CLOUDINARY", False):
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
