from datetime import date
from io import BytesIO
from unittest.mock import PropertyMock, patch

from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from digital_memory_timeline.config import build_configuration_error, collect_runtime_env

from .forms import EventForm, ProfileForm
from .models import Event, EventPhoto
from .management.commands.audit_event_images import (
    classify_image_reference,
    legacy_public_id_candidates,
)

User = get_user_model()


def create_test_image(name="memory.png"):
    file_obj = BytesIO()
    image = Image.new("RGB", (50, 50), color="navy")
    image.save(file_obj, "PNG")
    file_obj.seek(0)
    return SimpleUploadedFile(name, file_obj.read(), content_type="image/png")


class EventModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="owner@example.com", password="Secret123!")

    def test_display_date_for_year_precision(self):
        event = Event.objects.create(
            user=self.user,
            title="Started school",
            description="A big milestone",
            event_date=date(2010, 1, 1),
            date_precision=Event.DatePrecision.YEAR,
            category=Event.Category.ACADEMIC,
            mood=Event.Mood.HAPPY,
        )
        self.assertEqual(event.display_event_date(), "2010")

    def test_ordering_prefers_latest_event(self):
        older = Event.objects.create(
            user=self.user,
            title="Older",
            description="",
            event_date=date(2015, 1, 1),
            date_precision=Event.DatePrecision.YEAR,
            category=Event.Category.OTHER,
            mood=Event.Mood.NEUTRAL,
        )
        newer = Event.objects.create(
            user=self.user,
            title="Newer",
            description="",
            event_date=date(2020, 1, 1),
            date_precision=Event.DatePrecision.YEAR,
            category=Event.Category.OTHER,
            mood=Event.Mood.NEUTRAL,
        )
        self.assertEqual(Event.objects.first(), newer)
        self.assertEqual(Event.objects.last(), older)

    def test_image_reference_is_stored_on_event(self):
        event = Event.objects.create(
            user=self.user,
            title="Stored Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
            image=create_test_image(),
        )
        self.assertTrue(event.image.name)

    def test_image_url_prefers_storage_generated_url(self):
        event = Event.objects.create(
            user=self.user,
            title="Cloud Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        event.image.name = "timeline_images/sample.png"

        with patch.object(type(event.image), "url", new_callable=PropertyMock) as mock_url:
            mock_url.return_value = (
                "https://res.cloudinary.com/demo/image/upload/v123/timeline_images/sample.png"
            )
            self.assertEqual(
                event.image_url,
                "https://res.cloudinary.com/demo/image/upload/v123/timeline_images/sample.png",
            )

    def test_image_url_returns_empty_when_storage_url_is_unavailable(self):
        event = Event.objects.create(
            user=self.user,
            title="Cloud Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        event.image.name = "timeline_images/sample.png"

        with patch.object(type(event.image), "url", new_callable=PropertyMock) as mock_url:
            mock_url.side_effect = ValueError("url unavailable")
            self.assertEqual(event.image_url, "")

    def test_image_url_returns_empty_for_malformed_stored_reference(self):
        event = Event.objects.create(
            user=self.user,
            title="Malformed Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        event.image.name = "https://res.cloudinary.com/demo/image/upload/v123/bad-folder/sample.png"

        with patch.object(type(event.image), "url", new_callable=PropertyMock) as mock_url:
            mock_url.side_effect = ValueError("url unavailable")
            self.assertEqual(event.image_url, "")

    def test_image_url_falls_back_to_first_extra_photo(self):
        event = Event.objects.create(
            user=self.user,
            title="Gallery Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        extra_photo = EventPhoto.objects.create(event=event, image=create_test_image("extra.png"))

        with patch.object(type(extra_photo.image), "url", new_callable=PropertyMock) as mock_url:
            mock_url.return_value = "https://res.cloudinary.com/demo/image/upload/v123/timeline_images/extra.png"
            self.assertEqual(
                event.image_url,
                "https://res.cloudinary.com/demo/image/upload/v123/timeline_images/extra.png",
            )

    def test_delete_removes_stored_image_from_storage(self):
        event = Event.objects.create(
            user=self.user,
            title="Stored Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        event.image.name = "timeline_images/sample.png"

        with patch.object(event.image.storage, "delete") as mock_delete:
            event.delete()

        mock_delete.assert_called_once_with("timeline_images/sample.png")

    def test_save_deletes_previous_stored_image_when_image_changes(self):
        event = Event.objects.create(
            user=self.user,
            title="Stored Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        Event.objects.filter(pk=event.pk).update(image="timeline_images/old.png")
        event.refresh_from_db()
        event.image = "timeline_images/new.png"

        with patch.object(event.image.storage, "delete") as mock_delete:
            event.save()

        mock_delete.assert_called_once_with("timeline_images/old.png")

    def test_user_display_name_prefers_full_name(self):
        self.user.first_name = "Harsh"
        self.user.last_name = "Gupta"
        self.assertEqual(self.user.display_name, "Harsh Gupta")

    def test_user_avatar_initials_fall_back_to_email(self):
        self.user.first_name = ""
        self.user.last_name = ""
        self.assertEqual(self.user.avatar_initials, "O")

    def test_user_delete_removes_profile_image_from_storage(self):
        self.user.profile_image.name = "profile_images/avatar.png"

        with patch.object(self.user.profile_image.storage, "delete") as mock_delete:
            self.user.delete()

        mock_delete.assert_called_once_with("profile_images/avatar.png")

    def test_user_save_deletes_previous_profile_image_when_replaced(self):
        User.objects.filter(pk=self.user.pk).update(profile_image="profile_images/old.png")
        self.user.refresh_from_db()
        self.user.profile_image = "profile_images/new.png"

        with patch.object(self.user.profile_image.storage, "delete") as mock_delete:
            self.user.save()

        mock_delete.assert_called_once_with("profile_images/old.png")

    def test_user_delete_also_deletes_related_event_images(self):
        event = Event.objects.create(
            user=self.user,
            title="Stored Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        Event.objects.filter(pk=event.pk).update(image="timeline_images/sample.png")

        with patch("timeline.models.Event._delete_stored_image") as mock_delete:
            self.user.delete()

        mock_delete.assert_called_once_with("timeline_images/sample.png")

    def test_event_delete_removes_extra_photo_images(self):
        event = Event.objects.create(
            user=self.user,
            title="Gallery Event",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        extra_photo = EventPhoto.objects.create(event=event, image=create_test_image("gallery.png"))

        with patch.object(extra_photo.image.storage, "delete") as mock_delete:
            event.delete()

        mock_delete.assert_called_once()


class EventImageAuditCommandTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="owner@example.com", password="Secret123!")

    def test_classify_image_reference_detects_fixable_absolute_url(self):
        verdict, normalized = classify_image_reference(
            "https://res.cloudinary.com/demo/image/upload/v123/timeline_images/sample.png"
        )
        self.assertEqual(verdict, "fixable")
        self.assertEqual(normalized, "timeline_images/sample.png")

    def test_classify_image_reference_detects_malformed_cloudinary_value(self):
        verdict, normalized = classify_image_reference(
            "https:/res.cloudinary.com/timeline_images/h_aeklfk"
        )
        self.assertEqual(verdict, "fixable")
        self.assertEqual(normalized, "timeline_images/h_aeklfk")

    def test_legacy_public_id_candidates_include_previous_bad_prefix(self):
        self.assertEqual(
            legacy_public_id_candidates("timeline_images/sample.png"),
            [
                "https:/res.cloudinary.com/timeline_images/sample.png",
                "https://res.cloudinary.com/timeline_images/sample.png",
            ],
        )

    def test_audit_command_can_fix_absolute_url_reference(self):
        event = Event.objects.create(
            user=self.user,
            title="Stored Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        Event.objects.filter(pk=event.pk).update(
            image="https://res.cloudinary.com/demo/image/upload/v123/timeline_images/sample.png"
        )
        event.refresh_from_db()

        with patch("timeline.management.commands.audit_event_images.find_existing_asset_public_id", return_value=None):
            call_command("audit_event_images", "--fix")
        event.refresh_from_db()

        self.assertEqual(event.image.name, "timeline_images/sample.png")

    def test_audit_command_can_rename_legacy_cloudinary_asset(self):
        event = Event.objects.create(
            user=self.user,
            title="Stored Image",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.CAREER,
            mood=Event.Mood.HAPPY,
        )
        Event.objects.filter(pk=event.pk).update(image="timeline_images/sample.png")
        event.refresh_from_db()

        with patch(
            "timeline.management.commands.audit_event_images.find_existing_asset_public_id",
            return_value="https:/res.cloudinary.com/timeline_images/sample.png",
        ), patch("timeline.management.commands.audit_event_images.cloudinary.uploader.rename") as mock_rename:
            call_command("audit_event_images", "--fix")

        mock_rename.assert_called_once_with(
            "https:/res.cloudinary.com/timeline_images/sample.png",
            "timeline_images/sample.png",
            resource_type="image",
            overwrite=False,
            invalidate=True,
        )


class EventFormTests(TestCase):
    def test_month_precision_requires_month(self):
        form = EventForm(
            data={
                "title": "Graduation",
                "description": "Finished degree",
                "date_precision": Event.DatePrecision.MONTH,
                "year": 2020,
                "category": Event.Category.ACADEMIC,
                "mood": Event.Mood.AMAZING,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("month", form.errors)

    def test_day_precision_accepts_multiple_image_uploads(self):
        form = EventForm(
            data={
                "title": "Promotion",
                "description": "Career breakthrough",
                "date_precision": Event.DatePrecision.DAY,
                "year": 2024,
                "month": 5,
                "day": 14,
                "category": Event.Category.CAREER,
                "mood": Event.Mood.HAPPY,
            },
            files={"images": [create_test_image("one.png"), create_test_image("two.png")]},
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_existing_image_without_size_does_not_crash_validation(self):
        event = Event(
            title="Birthday",
            description="",
            event_date=date(2024, 5, 14),
            date_precision=Event.DatePrecision.DAY,
            category=Event.Category.PERSONAL,
            mood=Event.Mood.HAPPY,
        )
        event.image.name = "timeline_images/sample.png"
        form = EventForm(
            data={
                "title": "Birthday",
                "description": "",
                "date_precision": Event.DatePrecision.DAY,
                "year": 2024,
                "month": 5,
                "day": 14,
                "category": Event.Category.PERSONAL,
                "mood": Event.Mood.HAPPY,
            },
            instance=event,
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_profile_form_rejects_duplicate_email(self):
        existing_user = User.objects.create_user(email="taken@example.com", password="Secret123!")
        form = ProfileForm(
            data={
                "first_name": "Owner",
                "last_name": "User",
                "email": existing_user.email,
            },
            instance=User(email="owner@example.com"),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_save_uploaded_images_sets_primary_and_extra_photos(self):
        form = EventForm(
            data={
                "title": "Trip",
                "description": "Memories",
                "date_precision": Event.DatePrecision.DAY,
                "year": 2024,
                "month": 5,
                "day": 14,
                "category": Event.Category.TRAVEL,
                "mood": Event.Mood.HAPPY,
            },
            files={"images": [create_test_image("cover.png"), create_test_image("extra.png")]},
        )

        self.assertTrue(form.is_valid(), form.errors)

        event = form.save(commit=False)
        event.user = User.objects.create_user(email="trip@example.com", password="Secret123!")
        event.save()
        form.save_uploaded_images(event)
        event.refresh_from_db()

        self.assertTrue(event.image.name)
        self.assertEqual(event.photos.count(), 1)


class RuntimeConfigTests(SimpleTestCase):
    def test_collect_runtime_env_reads_expected_keys(self):
        env = {
            "MYSQL_DATABASE": "timeline_db",
            "MYSQL_USER": "root",
            "MYSQL_PASSWORD": "secret",
            "MYSQL_HOST": "localhost",
            "MYSQL_PORT": "3306",
            "CLOUDINARY_CLOUD_NAME": "cloud",
            "CLOUDINARY_API_KEY": "key",
            "CLOUDINARY_API_SECRET": "secret",
        }
        collected = collect_runtime_env(env)
        self.assertEqual(collected["MYSQL_DATABASE"], "timeline_db")
        self.assertEqual(collected["CLOUDINARY_CLOUD_NAME"], "cloud")

    def test_missing_mysql_settings_raise_clear_error(self):
        env = {
            "MYSQL_DATABASE": "",
            "MYSQL_USER": "",
            "MYSQL_PASSWORD": "",
            "MYSQL_HOST": "localhost",
            "MYSQL_PORT": "3306",
            "CLOUDINARY_CLOUD_NAME": "cloud",
            "CLOUDINARY_API_KEY": "key",
            "CLOUDINARY_API_SECRET": "secret",
        }
        error = build_configuration_error(env)
        self.assertIsNotNone(error)
        self.assertIn("Missing required MySQL environment variables", str(error))
        self.assertIn("MYSQL_DATABASE", str(error))

    def test_missing_cloudinary_settings_raise_clear_error(self):
        env = {
            "MYSQL_DATABASE": "timeline_db",
            "MYSQL_USER": "root",
            "MYSQL_PASSWORD": "secret",
            "MYSQL_HOST": "localhost",
            "MYSQL_PORT": "3306",
            "CLOUDINARY_CLOUD_NAME": "",
            "CLOUDINARY_API_KEY": "",
            "CLOUDINARY_API_SECRET": "",
        }
        error = build_configuration_error(env)
        self.assertIsNotNone(error)
        self.assertIn("Missing required Cloudinary environment variables", str(error))
        self.assertIn("CLOUDINARY_CLOUD_NAME", str(error))

    @override_settings(
        STORAGES={
            "default": {
                "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
            },
            "staticfiles": {
                "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
            },
        }
    )
    def test_cloudinary_storage_backend_can_be_configured(self):
        self.assertEqual(
            settings.STORAGES["default"]["BACKEND"],
            "cloudinary_storage.storage.MediaCloudinaryStorage",
        )
        self.assertEqual(settings.CLOUDINARY_STORAGE["PREFIX"], "")
        self.assertEqual(settings.MEDIA_URL, "/media/")


class TimelineViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(email="user@example.com", password="Secret123!")
        self.other_user = User.objects.create_user(email="other@example.com", password="Secret123!")
        self.event = Event.objects.create(
            user=self.user,
            title="First Job",
            description="Started a new chapter",
            event_date=date(2023, 6, 1),
            date_precision=Event.DatePrecision.MONTH,
            category=Event.Category.CAREER,
            mood=Event.Mood.REFLECTIVE,
        )
        Event.objects.create(
            user=self.other_user,
            title="Private Event",
            description="Should not appear",
            event_date=date(2022, 1, 1),
            date_precision=Event.DatePrecision.YEAR,
            category=Event.Category.PERSONAL,
            mood=Event.Mood.NEUTRAL,
        )

    def test_registration_page_loads(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("timeline:dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_authenticated_user_sees_only_own_events(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.get(reverse("timeline:event-list"))
        self.assertContains(response, "First Job")
        self.assertNotContains(response, "Private Event")

    def test_other_user_cannot_access_event_detail(self):
        self.client.login(email="other@example.com", password="Secret123!")
        response = self.client.get(reverse("timeline:event-detail", kwargs={"pk": self.event.pk}))
        self.assertEqual(response.status_code, 404)

    def test_search_and_filter_queries_work(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.get(
            reverse("timeline:event-list"),
            {"q": "Job", "category": Event.Category.CAREER, "year_from": "2023"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "First Job")

    def test_dashboard_context_contains_chart_data(self):
        self.client.login(email="user@example.com", password="Secret123!")
        self.user.first_name = "Harsh"
        self.user.save()
        response = self.client.get(reverse("timeline:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("mood_breakdown", response.context)
        self.assertContains(response, 'rel="manifest"')
        self.assertContains(response, '/static/js/charts.js')
        self.assertNotContains(response, "cdn.jsdelivr.net")
        self.assertContains(response, "Harsh, see your journey")

    def test_invalid_login_shows_error_message(self):
        response = self.client.post(
            reverse("login"),
            {"username": "missing@example.com", "password": "WrongPass123!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "No account matched that email and password. Please try again or create an account.",
        )

    def test_login_page_includes_pwa_metadata(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="theme-color"')
        self.assertContains(response, 'rel="manifest"')
        self.assertContains(response, 'apple-mobile-web-app-capable')
        self.assertContains(response, '/static/js/pwa.js')

    def test_manifest_endpoint_returns_install_metadata(self):
        response = self.client.get(reverse("manifest"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("application/manifest+json"))
        self.assertContains(response, '"display": "standalone"')
        self.assertContains(response, "app-icon-192.svg")

    def test_service_worker_endpoint_returns_javascript(self):
        response = self.client.get(reverse("service-worker"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("application/javascript"))
        self.assertContains(response, 'const CACHE_VERSION = "dmt-v5";')
        self.assertContains(response, "isAppCodeAsset")
        self.assertContains(response, reverse("offline"))

    def test_offline_page_is_publicly_available(self):
        response = self.client.get(reverse("offline"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "offline right now")

    def test_authenticated_layout_renders_profile_menu(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.get(reverse("timeline:dashboard"))
        self.assertContains(response, 'data-profile-menu')
        self.assertContains(response, 'aria-controls="profile-menu-panel"')
        self.assertContains(response, "Account details")
        self.assertContains(response, "Logout")
        self.assertNotContains(response, "My account")

    def test_account_detail_requires_login(self):
        response = self.client.get(reverse("timeline:account-detail"))
        self.assertEqual(response.status_code, 302)

    def test_account_detail_page_loads_for_logged_in_user(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.get(reverse("timeline:account-detail"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Save account details")
        self.assertContains(response, "Delete account")

    def test_logged_in_user_can_update_account_details(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.post(
            reverse("timeline:account-detail"),
            {
                "first_name": "Harsh",
                "last_name": "Gupta",
                "email": "user@example.com",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Harsh")
        self.assertEqual(self.user.last_name, "Gupta")

    def test_event_detail_shows_all_uploaded_photos(self):
        self.client.login(email="user@example.com", password="Secret123!")
        EventPhoto.objects.create(event=self.event, image=create_test_image("extra-1.png"))
        EventPhoto.objects.create(event=self.event, image=create_test_image("extra-2.png"))
        response = self.client.get(reverse("timeline:event-detail", kwargs={"pk": self.event.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="photo-grid"')

    def test_event_create_page_includes_upload_progress_ui(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.get(reverse("timeline:event-create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-upload-progress-form')
        self.assertContains(response, 'data-upload-progress')
        self.assertContains(response, '/static/js/memory-upload.js')

    def test_event_edit_page_does_not_include_upload_progress_ui(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.get(reverse("timeline:event-update", kwargs={"pk": self.event.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'data-upload-progress-form')
        self.assertNotContains(response, 'data-upload-progress')
        self.assertNotContains(response, '/static/js/memory-upload.js')

    def test_password_change_updates_existing_password(self):
        self.client.login(email="user@example.com", password="Secret123!")
        response = self.client.post(
            reverse("timeline:account-password"),
            {
                "old_password": "Secret123!",
                "new_password1": "FreshPass456!",
                "new_password2": "FreshPass456!",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("FreshPass456!"))

    def test_delete_account_removes_user_and_events(self):
        self.client.login(email="user@example.com", password="Secret123!")
        user_id = self.user.pk
        response = self.client.post(
            reverse("timeline:account-delete"),
            {"confirm": "on"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.filter(pk=user_id).exists())
        self.assertFalse(Event.objects.filter(user_id=user_id).exists())
