from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0025_normalize_office_phone"),
    ]

    operations = [
        migrations.AddField(
            model_name="supervisordailyreport",
            name="daily_expense_total",
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                help_text="Total daily job expenses in ETB",
                max_digits=12,
            ),
        ),
        migrations.AddField(
            model_name="supervisordailyreport",
            name="employees_attended_count",
            field=models.IntegerField(
                default=0,
                help_text="Number of employees who attended today",
            ),
        ),
    ]
