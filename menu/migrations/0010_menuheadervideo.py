import django.core.validators
from django.db import migrations, models


def seed(apps, schema_editor):
    apps.get_model("menu", "MenuHeaderVideo").objects.using(schema_editor.connection.alias).get_or_create(pk=1)


class Migration(migrations.Migration):
    dependencies = [("menu", "0009_welcomenotice")]

    operations = [
        migrations.CreateModel(
            name="MenuHeaderVideo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("video", models.FileField(blank=True, upload_to="menu/header_videos/", validators=[django.core.validators.FileExtensionValidator(["mp4"])], verbose_name="فایل ویدیو", help_text="MP4 با کدک H.264، حداکثر ۵۰ مگابایت. ویدیوی کوتاه و کم‌حجم پیشنهاد می‌شود.")),
                ("is_active", models.BooleanField(default=False, verbose_name="نمایش ویدیو")),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"verbose_name": "ویدیوی هدر منو", "verbose_name_plural": "ویدیوی هدر منو"},
        ),
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
