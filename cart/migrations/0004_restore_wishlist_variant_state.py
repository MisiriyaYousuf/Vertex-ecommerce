import django.db.models.deletion
from django.db import migrations, models


def ensure_variant_column(apps, schema_editor):
    Wishlist = apps.get_model("cart", "Wishlist")
    ProductVariant = apps.get_model("products", "ProductVariant")
    field = models.ForeignKey(
        ProductVariant,
        blank=True,
        null=True,
        on_delete=django.db.models.deletion.SET_NULL,
        related_name="wishlist_items",
    )
    field.set_attributes_from_name("variant")
    field.model = Wishlist

    table_name = Wishlist._meta.db_table
    with schema_editor.connection.cursor() as cursor:
        existing_columns = {
            column.name
            for column in schema_editor.connection.introspection.get_table_description(
                cursor, table_name
            )
        }

    if field.column not in existing_columns:
        schema_editor.add_field(Wishlist, field)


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
