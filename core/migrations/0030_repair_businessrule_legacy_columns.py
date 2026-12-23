from django.db import migrations


def repair_businessrule_columns(apps, schema_editor):
    connection = schema_editor.connection
    BusinessRule = apps.get_model('core', 'BusinessRule')

    table_name = BusinessRule._meta.db_table
    quote = schema_editor.quote_name

    with connection.cursor() as cursor:
        columns = connection.introspection.get_table_description(
            cursor,
            table_name
        )

    existing_columns = {column.name for column in columns}

    # Preserve old title and description text in the current content field.
    legacy_fields = [
        field for field in ('title', 'description')
        if field in existing_columns
    ]

    if 'content' in existing_columns and legacy_fields:
        expressions = [
            f"NULLIF({quote(field)}, '')"
            for field in legacy_fields
        ]

        combined_text = f"CONCAT_WS(E'\\n\\n', {', '.join(expressions)})"

        schema_editor.execute(
            f"""
            UPDATE {quote(table_name)}
            SET {quote('content')} = {combined_text}
            WHERE {quote('content')} IS NULL
               OR {quote('content')} = ''
            """
        )

    # Remove obsolete columns that should have been removed by migration 0014.
    for field in ('title', 'description'):
        if field in existing_columns:
            schema_editor.execute(
                f"""
                ALTER TABLE {quote(table_name)}
                DROP COLUMN {quote(field)}
                """
            )


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0029_repair_missing_database_columns'),
    ]

    operations = [
        migrations.RunPython(
            repair_businessrule_columns,
            migrations.RunPython.noop
        ),
    ]