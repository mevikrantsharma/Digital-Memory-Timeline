import django.contrib.auth.validators
import django.utils.timezone
from django.db import migrations, models

import timeline.managers


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("password", models.CharField(max_length=128, verbose_name="password")),
                ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
                ("is_superuser", models.BooleanField(default=False, help_text="Designates that this user has all permissions without explicitly assigning them.", verbose_name="superuser status")),
                ("first_name", models.CharField(blank=True, max_length=150, verbose_name="first name")),
                ("last_name", models.CharField(blank=True, max_length=150, verbose_name="last name")),
                ("is_staff", models.BooleanField(default=False, help_text="Designates whether the user can log into this admin site.", verbose_name="staff status")),
                ("is_active", models.BooleanField(default=True, help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.", verbose_name="active")),
                ("date_joined", models.DateTimeField(default=django.utils.timezone.now, verbose_name="date joined")),
                ("email", models.EmailField(max_length=254, unique=True)),
                ("groups", models.ManyToManyField(blank=True, help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.", related_name="user_set", related_query_name="user", to="auth.group", verbose_name="groups")),
                ("user_permissions", models.ManyToManyField(blank=True, help_text="Specific permissions for this user.", related_name="user_set", related_query_name="user", to="auth.permission", verbose_name="user permissions")),
            ],
            options={
                "abstract": False,
            },
            managers=[
                ("objects", timeline.managers.UserManager()),
            ],
        ),
        migrations.CreateModel(
            name="Event",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True)),
                ("event_date", models.DateField()),
                ("date_precision", models.CharField(choices=[("year", "Year"), ("month", "Month"), ("day", "Day")], default="day", max_length=10)),
                ("category", models.CharField(choices=[("academic", "Academic"), ("career", "Career"), ("personal", "Personal"), ("health", "Health"), ("relationship", "Relationship"), ("travel", "Travel"), ("project", "Project"), ("milestone", "Milestone"), ("challenge", "Challenge"), ("other", "Other")], max_length=20)),
                ("mood", models.CharField(choices=[("amazing", "Amazing"), ("happy", "Happy"), ("calm", "Calm"), ("neutral", "Neutral"), ("stressed", "Stressed"), ("sad", "Sad"), ("reflective", "Reflective")], max_length=20)),
                ("image", models.ImageField(blank=True, upload_to="timeline_images/")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="events", to="timeline.user")),
            ],
            options={
                "ordering": ["-event_date", "-created_at"],
            },
        ),
    ]
