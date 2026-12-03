from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


LEGACY_REASONS = {
    "Product is defective": "DEFECTIVE",
    "Product damaged": "DAMAGED",
    "Wrong product received": "WRONG_ITEM",
    "Received different size or color": "SIZE_ISSUE",
    "Product does not match description": "NOT_AS_DESCRIBED",
    "Changed my mind": "OTHER",
    "Other": "OTHER",
}


def populate_return_identity(apps, schema_editor):
    ReturnRequest = apps.get_model("wallet", "ReturnRequest")
    OrderItem = apps.get_model("orders", "OrderItem")
    for request in ReturnRequest.objects.select_related("order_item").iterator():
        item = OrderItem.objects.get(pk=request.order_item_id)
        request.order_id = item.order_id
        request.user_id = item.order.user_id
        request.return_id = f"RET{request.pk:03d}"
        request.reason = LEGACY_REASONS.get(request.reason, "OTHER")
        request.admin_note = request.review_note
        request.updated_at = request.requested_at
        request.save(update_fields=["order", "user", "return_id", "reason", "admin_note", "updated_at"])


class Migration(migrations.Migration):
    dependencies = [
        ("wallet", "0003_return_lifecycle"),
        ("orders", "0009_orderitem_delivered_at"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="returnrequest",
            name="order",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="return_requests",
                to="orders.order",
            ),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="user",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="return_requests",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="return_id",
            field=models.CharField(blank=True, max_length=20, null=True, unique=True),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="admin_note",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="updated_at",
            field=models.DateTimeField(null=True),
        ),
        migrations.RunPython(populate_return_identity, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="returnrequest",
            name="review_note",
        ),
        migrations.AlterField(
            model_name="returnrequest",
            name="order",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="return_requests",
                to="orders.order",
            ),
        ),
        migrations.AlterField(
            model_name="returnrequest",
            name="user",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="return_requests",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            model_name="returnrequest",
            name="order_item",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="return_request",
                to="orders.orderitem",
            ),
        ),
        migrations.AlterField(
            model_name="returnrequest",
            name="reason",
            field=models.CharField(
                choices=[
                    ("DEFECTIVE", "Defective Product"),
                    ("DAMAGED", "Damaged Product"),
                    ("WRONG_ITEM", "Wrong Product"),
                    ("SIZE_ISSUE", "Size Issue"),
                    ("NOT_AS_DESCRIBED", "Not as Described"),
                    ("OTHER", "Other"),
                ],
                max_length=30,
            ),
        ),
        migrations.AlterField(
            model_name="returnrequest",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
    ]
