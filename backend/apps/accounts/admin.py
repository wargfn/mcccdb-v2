from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "reputation", "is_faq_editor", "is_staff", "date_joined")
    list_filter = ("is_staff", "is_superuser", "is_active", "is_faq_editor")
    filter_horizontal = (
        "groups",
        "user_permissions",
        "owned_packs",
        "subscribed_custom_packs",
    )
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "MCCCDB Profile",
            {
                "fields": (
                    "reputation",
                    "bio",
                    "accent_color",
                    "is_faq_editor",
                    "is_share_decks",
                    "owned_packs",
                    "subscribed_custom_packs",
                )
            },
        ),
        (
            "Notifications",
            {
                "fields": (
                    "notif_author",
                    "notif_commenter",
                    "notif_mention",
                    "notif_follow",
                    "notif_successor",
                )
            },
        ),
    )
