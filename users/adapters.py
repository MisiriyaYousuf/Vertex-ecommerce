from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib import messages

from .models import UserProfile


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        """Repair profiles for existing social users and welcome them after login."""
        request._suppress_allauth_login_message = True
        user = sociallogin.user
        if user.pk and not user.is_superuser:
            UserProfile.objects.get_or_create(user=user, defaults={"phone": None})

        if user.pk:
            messages.success(request, f"Welcome {user.first_name or user.username}!")

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        if not user.is_superuser:
            UserProfile.objects.get_or_create(user=user, defaults={"phone": None})
        messages.success(request, f"Welcome {user.first_name or user.username}!")
        return user
