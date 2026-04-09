from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .forms import RegisterForm
from .models import Event, EventPhoto, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    add_form = RegisterForm
    model = User
    ordering = ("email",)
    list_display = ("email", "first_name", "last_name", "is_staff")
    search_fields = ("email", "first_name", "last_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "password1", "password2"),
            },
        ),
    )


class EventPhotoInline(admin.TabularInline):
    model = EventPhoto
    extra = 0


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "event_date", "date_precision", "category", "mood", "image_name")
    list_filter = ("date_precision", "category", "mood")
    search_fields = ("title", "description", "user__email")
    autocomplete_fields = ("user",)
    inlines = (EventPhotoInline,)

    @admin.display(description="Image name")
    def image_name(self, obj):
        return getattr(obj.image, "name", "") or "-"
