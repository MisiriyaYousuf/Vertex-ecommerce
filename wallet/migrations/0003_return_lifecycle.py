from django.db import migrations, models
import django.db.models.deletion


def close_legacy_approved_returns(apps, schema_editor):
    ReturnRequest = apps.get_model("wallet", "ReturnRequest")
    ReturnRequest.objects.filter(status="APPROVED").update(status="COMPLETED")


class Migration(migrations.Migration):
    dependencies = [
        ("wallet", "0002_cancellationrequest"),
    ]

    operations = [
        migrations.AlterField(
            model_name="returnrequest",
            name="order_item",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="return_request",
                to="orders.orderitem",
            ),
        ),
        migrations.AlterField(
            model_name="returnrequest",
            name="status",
            field=models.CharField(
                choices=[
                    ("PENDING", "Pending"),
                    ("APPROVED", "Approved"),
                    ("REJECTED", "Rejected"),
                    ("PICKUP_SCHEDULED", "Pickup Scheduled"),
                    ("PRODUCT_RECEIVED", "Product Received"),
                    ("REFUND_PROCESSING", "Refund Processing"),
                    ("REFUNDED", "Refunded"),
                    ("COMPLETED", "Completed"),
                ],
                default="PENDING",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="approved_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="description",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="quantity",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="refund_amount",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="return_instructions",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="returnrequest",
            name="resellable",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="wallettransaction",
            name="return_request",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="wallet_transactions",
                to="wallet.returnrequest",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="wallettransaction",
            name="wallet_unique_refund_per_item_type",
        ),
        migrations.AddConstraint(
            model_name="wallettransaction",
            constraint=models.UniqueConstraint(
                condition=models.Q(order_item__isnull=False, transaction_type="CANCEL_REFUND"),
                fields=("order_item", "transaction_type"),
                name="wallet_unique_cancellation_refund_per_item",
            ),
        ),
        migrations.AddConstraint(
            model_name="wallettransaction",
            constraint=models.UniqueConstraint(
                condition=models.Q(return_request__isnull=False, transaction_type="RETURN_REFUND"),
                fields=("return_request", "transaction_type"),
                name="wallet_unique_return_refund_per_request",
            ),
        ),
        migrations.RunPython(close_legacy_approved_returns, migrations.RunPython.noop),
    ]
