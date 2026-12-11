"""Private user decks, card slots, and version history."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class Deck(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="decks",
    )
    hero = models.ForeignKey(
        "cards.Card",
        on_delete=models.PROTECT,
        related_name="hero_decks",
    )
    last_pack = models.ForeignKey(
        "cards.Pack",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decks_using_as_last",
    )
    parent_decklist = models.ForeignKey(
        "social.Decklist",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="derived_decks",
    )

    name = models.CharField(max_length=255)
    description_md = models.TextField(blank=True, default="")
    tags = models.CharField(max_length=1024, blank=True, default="")

    major_version = models.PositiveSmallIntegerField(default=1)
    minor_version = models.PositiveSmallIntegerField(default=0)
    ignore_validation_warnings = models.BooleanField(
        default=False,
        help_text="Allow saving/publishing decks with house rules or experimental custom heroes.",
    )
    meta = models.JSONField(
        default=dict,
        blank=True,
        help_text="Selected aspect(s) and custom hero deckbuilding metadata.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["user", "-updated_at"]),
        ]

    @property
    def version(self) -> str:
        return f"{self.major_version}.{self.minor_version}"

    def __str__(self) -> str:
        return f"{self.name} ({self.hero.name}) v{self.version}"


class DeckSlot(models.Model):
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name="slots")
    card = models.ForeignKey("cards.Card", on_delete=models.PROTECT, related_name="deck_slots")
    quantity = models.PositiveSmallIntegerField(default=1)
    ignore_deck_limit = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["deck", "card"], name="unique_deck_card_slot"),
        ]

    def __str__(self) -> str:
        return f"{self.quantity}x {self.card.name}"


class DeckChange(models.Model):
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name="changes")
    version = models.CharField(max_length=16)
    variation = models.JSONField(default=dict)
    is_saved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.deck.name} change v{self.version}"
