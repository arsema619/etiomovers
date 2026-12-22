
from django.db import migrations


def repair_completed_at(apps, schema_editor):
    Booking = apps.get_model('core', 'Booking')
    table_name = Booking._meta.db_table
    field = Booking._meta.get_field('completed_at')

    with schema_editor.connection.cursor() as cursor:
        columns = schema_editor.connection.introspection.get_table_description(
            cursor,
            table_name
        )

    existing_columns = {column.name for column in columns}

    if field.column not in existing_columns:
        schema_editor.add_field(Booking, field)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0027_alter_employeeexpense_category'),
    ]

    operations = [
        migrations.RunPython(
            repair_completed_at,
            migrations.RunPython.noop
        ),
    ]
