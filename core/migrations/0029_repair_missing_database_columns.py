from django.db import migrations


def repair_missing_columns(apps, schema_editor):

    models_and_fields = [
        ('core', 'Booking', 'completed_at'),
        ('core', 'BusinessRule', 'content'),
        ('core', 'MonthlyExpense', 'payment'),
    ]

    connection = schema_editor.connection

    with connection.cursor() as cursor:

        for app_label, model_name, field_name in models_and_fields:

            Model = apps.get_model(app_label, model_name)

            table_name = Model._meta.db_table
            field = Model._meta.get_field(field_name)

            columns = connection.introspection.get_table_description(
                cursor,
                table_name
            )

            existing_columns = {
                column.name for column in columns
            }

            if field.column not in existing_columns:
                schema_editor.add_field(Model, field)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0028_repair_booking_completed_at'),
    ]

    operations = [
        migrations.RunPython(
            repair_missing_columns,
            migrations.RunPython.noop
        ),
    ]