import logging
from datetime import date

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

from .managers import UserManager

logger = logging.getLogger(__name__)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    profile_image = models.ImageField(upload_to="profile_images/", blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    def __str__(self) -> str:
        return self.email

    @property
    def display_name(self) -> str:
        full_name = self.get_full_name().strip()
        if full_name:
            return full_name
        if self.first_name.strip():
            return self.first_name.strip()
        return self.email

    @property
    def avatar_initials(self) -> str:
        name_parts = [part for part in self.get_full_name().split() if part]
        if len(name_parts) >= 2:
            return f"{name_parts[0][0]}{name_parts[1][0]}".upper()
        if len(name_parts) == 1:
            return name_parts[0][0].upper()
        if self.first_name.strip():
            return self.first_name.strip()[0].upper()
        return (self.email[:1] or "U").upper()

    @property
    def profile_image_url(self) -> str:
        if not self.profile_image:
            return ""

        try:
            return self.profile_image.url
        except Exception:
            return ""

    def _delete_stored_profile_image(self, image_name: str) -> None:
        if not image_name:
            return

        try:
            self.profile_image.storage.delete(image_name)
        except Exception:
            logger.warning(
                "Failed to delete stored profile image.",
                extra={"user_id": self.pk, "image_name": image_name},
            )

    def save(self, *args, **kwargs):
        previous_profile_image_name = ""
        if self.pk:
            previous_profile_image_name = (
                type(self)
                .objects.filter(pk=self.pk)
                .values_list("profile_image", flat=True)
                .first()
                or ""
            )

        super().save(*args, **kwargs)

        current_profile_image_name = getattr(self.profile_image, "name", "") or ""
        if previous_profile_image_name and previous_profile_image_name != current_profile_image_name:
            self._delete_stored_profile_image(previous_profile_image_name)

    def delete(self, *args, **kwargs):
        profile_image_name = getattr(self.profile_image, "name", "") or ""
        related_events = list(self.events.all())
        for event in related_events:
            event.delete()
        super().delete(*args, **kwargs)
        self._delete_stored_profile_image(profile_image_name)


class Event(models.Model):
    class DatePrecision(models.TextChoices):
        YEAR = "year", "Year"
        MONTH = "month", "Month"
        DAY = "day", "Day"

    class Category(models.TextChoices):
        ACADEMIC = "academic", "Academic"
        CAREER = "career", "Career"
        PERSONAL = "personal", "Personal"
        HEALTH = "health", "Health"
        RELATIONSHIP = "relationship", "Relationship"
        TRAVEL = "travel", "Travel"
        PROJECT = "project", "Project"
        MILESTONE = "milestone", "Milestone"
        CHALLENGE = "challenge", "Challenge"
        OTHER = "other", "Other"

    class Mood(models.TextChoices):
        AMAZING = "amazing", "Amazing"
        HAPPY = "happy", "Happy"
        CALM = "calm", "Calm"
        NEUTRAL = "neutral", "Neutral"
        STRESSED = "stressed", "Stressed"
        SAD = "sad", "Sad"
        REFLECTIVE = "reflective", "Reflective"

    user = models.ForeignKey(
        "timeline.User",
        on_delete=models.CASCADE,
        related_name="events",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_date = models.DateField()
    date_precision = models.CharField(
        max_length=10,
        choices=DatePrecision.choices,
        default=DatePrecision.DAY,
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    mood = models.CharField(max_length=20, choices=Mood.choices)
    image = models.ImageField(upload_to="timeline_images/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-event_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.display_event_date()})"

    def clean(self) -> None:
        super().clean()
        if self.event_date and self.event_date > date.today():
            raise ValidationError({"event_date": "Event date cannot be in the future."})

    def display_event_date(self) -> str:
        if self.date_precision == self.DatePrecision.YEAR:
            return self.event_date.strftime("%Y")
        if self.date_precision == self.DatePrecision.MONTH:
            return self.event_date.strftime("%B %Y")
        return self.event_date.strftime("%d %b %Y")

    @property
    def event_year(self) -> int:
        return self.event_date.year

    @property
    def image_url(self) -> str:
        if not self.image:
            first_extra_photo = self.photos.order_by("created_at", "pk").first()
            return first_extra_photo.image_url if first_extra_photo else ""

        try:
            return self.image.url
        except Exception:
            return ""

    @property
    def gallery_image_urls(self) -> list[str]:
        urls: list[str] = []
        primary_url = self.image_url
        if primary_url:
            urls.append(primary_url)
        for photo in self.photos.order_by("created_at", "pk"):
            photo_url = photo.image_url
            if photo_url and photo_url not in urls:
                urls.append(photo_url)
        return urls

    def _delete_stored_image(self, image_name: str) -> None:
        if not image_name:
            return

        try:
            self.image.storage.delete(image_name)
        except Exception:
            logger.warning(
                "Failed to delete stored event image.",
                extra={"event_id": self.pk, "image_name": image_name},
            )

    def save(self, *args, **kwargs):
        previous_image_name = ""
        if self.pk:
            previous_image_name = (
                type(self).objects.filter(pk=self.pk).values_list("image", flat=True).first() or ""
            )

        super().save(*args, **kwargs)

        current_image_name = getattr(self.image, "name", "") or ""
        if previous_image_name and previous_image_name != current_image_name:
            self._delete_stored_image(previous_image_name)

    def delete(self, *args, **kwargs):
        image_name = getattr(self.image, "name", "") or ""
        related_photos = list(self.photos.all())
        for photo in related_photos:
            photo.delete()
        super().delete(*args, **kwargs)
        self._delete_stored_image(image_name)

    def get_absolute_url(self):
        return reverse("timeline:event-detail", kwargs={"pk": self.pk})


class EventPhoto(models.Model):
    event = models.ForeignKey(
        "timeline.Event",
        on_delete=models.CASCADE,
        related_name="photos",
    )
    image = models.ImageField(upload_to="timeline_images/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self) -> str:
        return f"Photo for {self.event.title}"

    @property
    def image_url(self) -> str:
        try:
            return self.image.url
        except Exception:
            return ""

    def _delete_stored_image(self, image_name: str) -> None:
        if not image_name:
            return

        try:
            self.image.storage.delete(image_name)
        except Exception:
            logger.warning(
                "Failed to delete stored event photo image.",
                extra={"event_photo_id": self.pk, "image_name": image_name},
            )

    def delete(self, *args, **kwargs):
        image_name = getattr(self.image, "name", "") or ""
        super().delete(*args, **kwargs)
        self._delete_stored_image(image_name)
