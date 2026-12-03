from django import forms
from .models import ReturnRequest


class ReturnRequestForm(forms.Form):
    RETURN_REASONS = ReturnRequest.REASON_CHOICES
    return_reason = forms.ChoiceField(
        choices=[("", "Select a reason"), *RETURN_REASONS]
    )
    description = forms.CharField(
        required=False,
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Describe the issue"}),
    )
