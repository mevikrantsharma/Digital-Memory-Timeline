from datetime import date

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import Event, EventPhoto

User = get_user_model()

MAX_IMAGE_SIZE = 5 * 1024 * 1024


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if not data:
            return []
        if isinstance(data, (list, tuple)):
            return [single_file_clean(item, initial) for item in data]
        return [single_file_clean(data, initial)]


class LoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={"placeholder": "you@example.com"}),
    )
    error_messages = {
        "invalid_login": "No account matched that email and password. Please try again or create an account.",
        "inactive": "This account is inactive.",
    }


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget = forms.EmailInput(
            attrs={"placeholder": "you@example.com"}
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name = self.cleaned_data.get("last_name", "")
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    remove_profile_image = forms.BooleanField(required=False)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "profile_image")
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Last name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        queryset = User.objects.exclude(pk=self.instance.pk).filter(email__iexact=email)
        if queryset.exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean_profile_image(self):
        image = self.cleaned_data.get("profile_image")
        if image:
            image_size = getattr(image, "size", None)
            if image_size is not None and image_size > MAX_IMAGE_SIZE:
                raise ValidationError("Profile image size must be 5 MB or less.")
            content_type = getattr(image, "content_type", "")
            if content_type and not content_type.startswith("image/"):
                raise ValidationError("Only image uploads are allowed.")
        return image

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("remove_profile_image") and not self.cleaned_data.get("profile_image"):
            user.profile_image = ""
        if commit:
            user.save()
        return user


class ProfilePasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].widget.attrs.update({"placeholder": "Current password"})
        self.fields["new_password1"].widget.attrs.update({"placeholder": "New password"})
        self.fields["new_password2"].widget.attrs.update({"placeholder": "Confirm new password"})


class DeleteAccountForm(forms.Form):
    confirm = forms.BooleanField(
        required=True,
        label="I understand this will permanently delete my account and memories.",
    )


class EventForm(forms.ModelForm):
    images = MultipleFileField(
        required=False,
        label="Photos",
        help_text="Choose one or more photos for this memory.",
    )
    year = forms.IntegerField(
        min_value=1900,
        max_value=date.today().year,
        required=True,
        help_text="Always required, even for year-only memories.",
    )
    month = forms.IntegerField(min_value=1, max_value=12, required=False)
    day = forms.IntegerField(min_value=1, max_value=31, required=False)

    class Meta:
        model = Event
        fields = ("title", "description", "date_precision", "category", "mood")
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Add the story behind this memory..."}
            ),
            "title": forms.TextInput(
                attrs={"placeholder": "Promotion, graduation, first solo trip..."}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields(
            [
                "title",
                "description",
                "date_precision",
                "year",
                "month",
                "day",
                "category",
                "mood",
                "images",
            ]
        )
        if self.instance and self.instance.pk:
            self.fields["year"].initial = self.instance.event_date.year
            if self.instance.date_precision in (
                Event.DatePrecision.MONTH,
                Event.DatePrecision.DAY,
            ):
                self.fields["month"].initial = self.instance.event_date.month
            if self.instance.date_precision == Event.DatePrecision.DAY:
                self.fields["day"].initial = self.instance.event_date.day
        self.fields["month"].help_text = "Required for month and day precision."
        self.fields["day"].help_text = "Required only for day precision."

    def clean_images(self):
        images = self.cleaned_data.get("images", [])
        for image in images:
            image_size = getattr(image, "size", None)
            if image_size is not None and image_size > MAX_IMAGE_SIZE:
                raise ValidationError("Each image must be 5 MB or less.")
            content_type = getattr(image, "content_type", "")
            if content_type and not content_type.startswith("image/"):
                raise ValidationError("Only image uploads are allowed.")
        return images

    def clean(self):
        cleaned_data = super().clean()
        precision = cleaned_data.get("date_precision")
        year = cleaned_data.get("year")
        month = cleaned_data.get("month")
        day = cleaned_data.get("day")

        if not year or not precision:
            return cleaned_data

        if precision in (Event.DatePrecision.MONTH, Event.DatePrecision.DAY) and not month:
            self.add_error("month", "Month is required for this date precision.")
            return cleaned_data

        if precision == Event.DatePrecision.DAY and not day:
            self.add_error("day", "Day is required for day precision.")
            return cleaned_data

        normalized_month = month or 1
        normalized_day = day or 1

        try:
            event_date = date(year, normalized_month, normalized_day)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

        if event_date > date.today():
            raise ValidationError("Event date cannot be in the future.")

        cleaned_data["event_date"] = event_date
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.event_date = self.cleaned_data["event_date"]
        if commit:
            instance.save()
        return instance

    def save_uploaded_images(self, event: Event) -> None:
        images = list(self.cleaned_data.get("images", []))
        if not images:
            return

        if not event.image:
            event.image = images.pop(0)
            event.save()

        for image in images:
            EventPhoto.objects.create(event=event, image=image)
