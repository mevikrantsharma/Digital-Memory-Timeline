from django.urls import path

from .views import (
    AccountDeleteView,
    AccountDetailView,
    AccountPasswordChangeView,
    DashboardView,
    EventCreateView,
    EventDeleteView,
    EventDetailView,
    EventListView,
    EventUpdateView,
    HomeRedirectView,
)

app_name = "timeline"

urlpatterns = [
    path("", HomeRedirectView.as_view(), name="home"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("account/", AccountDetailView.as_view(), name="account-detail"),
    path("account/password/", AccountPasswordChangeView.as_view(), name="account-password"),
    path("account/delete/", AccountDeleteView.as_view(), name="account-delete"),
    path("timeline/", EventListView.as_view(), name="event-list"),
    path("timeline/new/", EventCreateView.as_view(), name="event-create"),
    path("timeline/<int:pk>/", EventDetailView.as_view(), name="event-detail"),
    path("timeline/<int:pk>/edit/", EventUpdateView.as_view(), name="event-update"),
    path("timeline/<int:pk>/delete/", EventDeleteView.as_view(), name="event-delete"),
]
