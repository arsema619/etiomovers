from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0023_alter_supervisordailyreport_employees_present_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="CompanyDocument",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "signature_image",
                    models.FileField(
                        blank=True,
                        help_text="Scanned authorized signature image (PNG/JPG).",
                        null=True,
                        upload_to="company/signature/",
                    ),
                ),
                (
                    "stamp_image",
                    models.FileField(
                        blank=True,
                        help_text="Scanned company stamp / seal image (PNG, ideally transparent).",
                        null=True,
                        upload_to="company/stamp/",
                    ),
                ),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Company Document Settings",
                "verbose_name_plural": "Company Document Settings",
            },
        ),
    ]
