from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("orders", "0008_order_coupon_discount")]

    operations = [
        migrations.AddField(
            model_name="orderitem",
            name="delivered_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
