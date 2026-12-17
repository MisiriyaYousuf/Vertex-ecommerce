import django.db.models.deletion
from django.db import migrations, models


def ensure_variant_column(apps, schema_editor):
    wishlist_model = apps.get_model("cart", "Wishlist")
    variant_model = apps.get_model("products", "ProductVariant")
    field = models.ForeignKey(
        variant_model,
        blank=True,
        null=True,
        on_delete=django.db.models.deletion.SET_NULL,
        related_name="wishlist_items",
    )
    field.set_attributes_from_name("variant")
    field.model = wishlist_model

    with schema_editor.connection.cursor() as cursor:
        columns = {
            column.name
            for column in schema_editor.connection.introspection.get_table_description(
                cursor, wishlist_model._meta.db_table
            )
        }

    if field.column not in columns:
        schema_editor.add_field(wishlist_model, field)


class Migration(migrations.Migration):
    dependencies = [
        ("cart", "0003_drop_wishlist_variant_state"),
        ("products", "0004_product_brand"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunPython(
                    ensure_variant_column,
                    reverse_code=migrations.RunPython.noop,
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name="wishlist",
                    name="variant",
                    field=models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="wishlist_items",
                        to="products.productvariant",
                    ),
                ),
            ],
        ),
    ]
