from collections import Counter, defaultdict

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import (
    DeleteAccountForm,
    EventForm,
    LoginForm,
    ProfileForm,
    ProfilePasswordChangeForm,
    RegisterForm,
)
from .models import Event

User = get_user_model()


class HomeRedirectView(LoginRequiredMixin, TemplateView):
    template_name = "timeline/dashboard.html"

    def get(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        return redirect("timeline:dashboard")


class EmailLoginView(LoginView):
    authentication_form = LoginForm
    template_name = "registration/login.html"


class WebManifestView(TemplateView):
    template_name = "pwa/manifest.webmanifest"
    content_type = "application/manifest+json"


class ServiceWorkerView(TemplateView):
    template_name = "pwa/service-worker.js"
    content_type = "application/javascript"


class OfflineView(TemplateView):
    template_name = "pwa/offline.html"


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("timeline:dashboard")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, "Welcome to your Digital Memory Timeline.")
        return response


class AccountDetailView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = ProfileForm
    template_name = "registration/account_detail.html"
    success_url = reverse_lazy("timeline:account-detail")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, "Your account details were updated.")
        return super().form_valid(form)


class AccountPasswordChangeView(LoginRequiredMixin, FormView):
    form_class = ProfilePasswordChangeForm
    template_name = "registration/password_change.html"
    success_url = reverse_lazy("timeline:account-detail")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = form.save()
        update_session_auth_hash(self.request, user)
        messages.success(self.request, "Your password has been changed.")
        return super().form_valid(form)


class AccountDeleteView(LoginRequiredMixin, FormView):
    form_class = DeleteAccountForm
    template_name = "registration/account_confirm_delete.html"
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        user = self.request.user
        logout(self.request)
        user.delete()
        messages.success(self.request, "Your account was deleted permanently.")
        return super().form_valid(form)


class UserEventQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return Event.objects.filter(user=self.request.user).prefetch_related("photos")


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "timeline/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        events = Event.objects.filter(user=self.request.user)
        recent_events = list(events[:5])

        mood_counts = Counter()
        category_counts = Counter()
        yearly_counts = defaultdict(int)
        for event in events:
            mood_counts[event.get_mood_display()] += 1
            category_counts[event.get_category_display()] += 1
            yearly_counts[str(event.event_date.year)] += 1

        context.update(
            {
                "total_events": events.count(),
                "recent_events": recent_events,
                "category_breakdown": dict(category_counts),
                "mood_breakdown": dict(mood_counts),
                "yearly_breakdown": dict(sorted(yearly_counts.items())),
                "mood_chart_labels": "|".join(mood_counts.keys()),
                "mood_chart_values": "|".join(str(value) for value in mood_counts.values()),
                "category_chart_labels": "|".join(category_counts.keys()),
                "category_chart_values": "|".join(
                    str(value) for value in category_counts.values()
                ),
                "yearly_chart_labels": "|".join(sorted(yearly_counts.keys())),
                "yearly_chart_values": "|".join(
                    str(yearly_counts[key]) for key in sorted(yearly_counts.keys())
                ),
                "latest_event": recent_events[0] if recent_events else None,
            }
        )
        return context


class EventListView(UserEventQuerysetMixin, ListView):
    model = Event
    paginate_by = 9
    template_name = "timeline/event_list.html"
    context_object_name = "events"

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get("q", "").strip()
        category = self.request.GET.get("category", "").strip()
        mood = self.request.GET.get("mood", "").strip()
        year_from = self.request.GET.get("year_from", "").strip()
        year_to = self.request.GET.get("year_to", "").strip()
        sort = self.request.GET.get("sort", "newest")

        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) | Q(description__icontains=query)
            )
        if category:
            queryset = queryset.filter(category=category)
        if mood:
            queryset = queryset.filter(mood=mood)
        if year_from.isdigit():
            queryset = queryset.filter(event_date__year__gte=int(year_from))
        if year_to.isdigit():
            queryset = queryset.filter(event_date__year__lte=int(year_to))

        if sort == "oldest":
            queryset = queryset.order_by("event_date", "created_at")
        else:
            queryset = queryset.order_by("-event_date", "-created_at")

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Event.Category
        context["moods"] = Event.Mood
        context["filters"] = {
            "q": self.request.GET.get("q", ""),
            "category": self.request.GET.get("category", ""),
            "mood": self.request.GET.get("mood", ""),
            "year_from": self.request.GET.get("year_from", ""),
            "year_to": self.request.GET.get("year_to", ""),
            "sort": self.request.GET.get("sort", "newest"),
        }
        context["total_filtered"] = self.get_queryset().count()
        return context


class EventDetailView(UserEventQuerysetMixin, DetailView):
    model = Event
    template_name = "timeline/event_detail.html"
    context_object_name = "event"


class EventCreateView(LoginRequiredMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = "timeline/event_form.html"

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        form.save_uploaded_images(self.object)
        messages.success(self.request, "Memory added to your timeline.")
        return redirect(self.object)


class EventUpdateView(UserEventQuerysetMixin, UpdateView):
    model = Event
    form_class = EventForm
    template_name = "timeline/event_form.html"
    context_object_name = "event"

    def form_valid(self, form):
        self.object = form.save()
        form.save_uploaded_images(self.object)
        messages.success(self.request, "Memory updated successfully.")
        return redirect(self.object)


class EventDeleteView(UserEventQuerysetMixin, DeleteView):
    model = Event
    template_name = "timeline/event_confirm_delete.html"
    success_url = reverse_lazy("timeline:event-list")
    context_object_name = "event"

    def form_valid(self, form):
        messages.success(self.request, "Memory deleted from your timeline.")
        return super().form_valid(form)
