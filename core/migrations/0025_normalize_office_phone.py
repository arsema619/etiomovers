from django.db import migrations

VALID_OFFICE_PHONES = ("0973161615", "0973333778", "0912430457")


def normalize_office_phone(apps, schema_editor):
    """Every booking must be registered against one of the three office
    phone numbers. Fix any legacy rows that hold an invalid value."""
    Booking = apps.get_model("core", "Booking")
    Booking.objects.exclude(
        office_phone__in=VALID_OFFICE_PHONES
    ).update(office_phone="0973161615")


def reverse_fn(apps, schema_editor):
    # Old invalid values cannot be reconstructed; this is a one-way fix.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0024_companydocument"),
    ]

    operations = [
        migrations.RunPython(normalize_office_phone, reverse_fn),
    ]
