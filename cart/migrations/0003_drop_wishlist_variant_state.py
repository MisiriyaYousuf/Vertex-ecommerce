from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("cart", "0002_wishlist_variant"),
    ]

    operations = [
        # Keep any existing variant_id column in place. Older deployments may
        # not have applied 0002 yet, and wishlist writes must not depend on it.
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.RemoveField(
                    model_name="wishlist",
                    name="variant",
                ),
            ],
        ),
    ]
