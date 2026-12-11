"""Custom User model with Marvel Champions pack collection and custom content subscriptions."""

from __future__ import annotations

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    reputation = models.IntegerField(default=0)
    bio = models.TextField(blank=True, default="")
    accent_color = models.CharField(max_length=32, blank=True, default="")
    is_faq_editor = models.BooleanField(default=False)
    is_share_decks = models.BooleanField(default=False)

    # Notification preferences (mirrors legacy User preferences)
    notif_author = models.BooleanField(default=True)
    notif_commenter = models.BooleanField(default=True)
    notif_mention = models.BooleanField(default=True)
    notif_follow = models.BooleanField(default=True)
    notif_successor = models.BooleanField(default=True)

    # Collection & custom content opt-in
    owned_packs = models.ManyToManyField(
        "cards.Pack",
        blank=True,
        related_name="owners",
        help_text="Official or custom packs owned by this user.",
    )
    subscribed_custom_packs = models.ManyToManyField(
        "cards.Pack",
        blank=True,
        related_name="subscribers",
        help_text="Published custom content packs enabled in this user's deckbuilder.",
    )
    following = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="followers",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def max_decks(self) -> int:
        return 2 * (200 + self.reputation // 10)

    def __str__(self) -> str:
        return self.username
