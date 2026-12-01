from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0002_address_is_deleted"),
    ]

    operations = [
        migrations.AlterField(
            model_name="userprofile",
            name="phone",
            field=models.CharField(blank=True, max_length=10, null=True, unique=True),
        ),
    ]
