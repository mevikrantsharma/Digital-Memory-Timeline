from __future__ import annotations

from urllib.parse import urlparse

import cloudinary.api
import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinaryError
from cloudinary.exceptions import NotFound
from django.core.management.base import BaseCommand

from timeline.models import Event


EXPECTED_PREFIX = "timeline_images/"


def normalize_image_name(image_name: str) -> str | None:
    if not image_name:
        return None

    candidate = image_name.strip()
    if not candidate:
        return None

    if candidate.startswith(("http://", "https://")):
        parsed = urlparse(candidate)
        marker = "/upload/"
        if marker in parsed.path:
            candidate = parsed.path.split(marker, 1)[1].lstrip("/")
            segments = candidate.split("/")
            if segments and segments[0].startswith("v") and segments[0][1:].isdigit():
                candidate = "/".join(segments[1:])
        elif EXPECTED_PREFIX in parsed.path:
            candidate = parsed.path.split(EXPECTED_PREFIX, 1)[1].lstrip("/")
            candidate = f"{EXPECTED_PREFIX}{candidate}"
        else:
            return None

    if "res.cloudinary.com/" in candidate and EXPECTED_PREFIX in candidate:
        candidate = candidate.split(EXPECTED_PREFIX, 1)[1].lstrip("/")
        candidate = f"{EXPECTED_PREFIX}{candidate}"

    candidate = candidate.lstrip("/")

    duplicate_prefix = f"{EXPECTED_PREFIX}{EXPECTED_PREFIX}"
    while candidate.startswith(duplicate_prefix):
        candidate = candidate[len(EXPECTED_PREFIX):]

    if candidate.startswith(EXPECTED_PREFIX):
        return candidate

    if "/" not in candidate:
        return f"{EXPECTED_PREFIX}{candidate}"

    return None


def classify_image_reference(image_name: str) -> tuple[str, str | None]:
    normalized = normalize_image_name(image_name)
    if not image_name:
        return "missing", None
    if normalized is None:
        return "unfixable", None
    if normalized != image_name:
        return "fixable", normalized
    return "ok", normalized


def legacy_public_id_candidates(normalized_name: str | None) -> list[str]:
    if not normalized_name:
        return []

    return [
        f"https:/res.cloudinary.com/{normalized_name}",
        f"https://res.cloudinary.com/{normalized_name}",
    ]


def find_existing_asset_public_id(image_name: str, normalized_name: str | None) -> str | None:
    candidates = []
    for candidate in [image_name, normalized_name, *legacy_public_id_candidates(normalized_name)]:
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    for candidate in candidates:
        try:
            cloudinary.api.resource(candidate, resource_type="image", type="upload")
            return candidate
        except NotFound:
            continue
        except CloudinaryError:
            return None

    return None


class Command(BaseCommand):
    help = "Audit stored Event.image references and optionally normalize malformed values."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fix",
            action="store_true",
            help="Rewrite clearly malformed Event.image values into the expected storage name format.",
        )

    def handle(self, *args, **options):
        should_fix = options["fix"]
        events = Event.objects.exclude(image="").order_by("id")

        if not events.exists():
            self.stdout.write(self.style.WARNING("No events with images were found."))
            return

        fixed_count = 0
        renamed_count = 0
        for event in events:
            image_name = getattr(event.image, "name", "") or ""
            verdict, normalized = classify_image_reference(image_name)

            if should_fix and verdict == "fixable" and normalized:
                event.image.name = normalized
                event.save(update_fields=["image"])
                fixed_count += 1
                verdict = "fixed"
                image_name = normalized

            asset_public_id = find_existing_asset_public_id(image_name, normalized)
            asset_status = "missing"
            if asset_public_id == image_name:
                asset_status = "ok"
            elif asset_public_id:
                asset_status = f"legacy:{asset_public_id}"

            if should_fix and normalized and asset_public_id and asset_public_id != normalized:
                try:
                    cloudinary.uploader.rename(
                        asset_public_id,
                        normalized,
                        resource_type="image",
                        overwrite=False,
                        invalidate=True,
                    )
                    renamed_count += 1
                    asset_public_id = normalized
                    asset_status = "renamed"
                except CloudinaryError as exc:
                    asset_status = f"rename_failed:{exc}"

            try:
                resolved_url = event.image.url
            except Exception as exc:
                resolved_url = f"<unavailable: {exc}>"

            self.stdout.write(
                "\n".join(
                    [
                        f"Event {event.id}: {event.title}",
                        f"  stored_name: {image_name or '<empty>'}",
                        f"  resolved_url: {resolved_url}",
                        f"  verdict: {verdict}",
                        f"  suggested_name: {normalized or '<none>'}",
                        f"  asset_status: {asset_status}",
                        f"  asset_public_id: {asset_public_id or '<none>'}",
                    ]
                )
            )

        if should_fix:
            self.stdout.write(self.style.SUCCESS(f"Normalized {fixed_count} event image reference(s)."))
            self.stdout.write(self.style.SUCCESS(f"Renamed {renamed_count} Cloudinary asset(s)."))
