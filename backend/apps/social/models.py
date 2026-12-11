"""Community Decklists, Comments, Card Reviews, FAQs, Likes, and Favorites."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class Decklist(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="decklists",
    )
    hero = models.ForeignKey(
        "cards.Card",
        on_delete=models.PROTECT,
        related_name="hero_decklists",
    )
    last_pack = models.ForeignKey(
        "cards.Pack",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decklists_using_as_last",
    )
    source_deck = models.ForeignKey(
        "decks.Deck",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="published_decklists",
    )
    precedent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="successors",
    )

    name = models.CharField(max_length=255)
    name_canonical = models.CharField(max_length=255, db_index=True, blank=True, default="")
    description_md = models.TextField(blank=True, default="")
    description_html = models.TextField(blank=True, default="")
    tags = models.CharField(max_length=1024, blank=True, default="")
    signature = models.CharField(max_length=64, db_index=True)
    version = models.CharField(max_length=16, default="1.0")
    meta = models.JSONField(default=dict, blank=True)

    # Cached social counters & popularity score
    nb_votes = models.IntegerField(default=0, db_index=True)
    nb_favorites = models.IntegerField(default=0, db_index=True)
    nb_comments = models.IntegerField(default=0)
    popularity_score = models.FloatField(default=0.0, db_index=True)

    votes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="voted_decklists",
    )
    favorites = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="favorite_decklists",
    )

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} by {self.user.username}"


class DecklistSlot(models.Model):
    decklist = models.ForeignKey(Decklist, on_delete=models.CASCADE, related_name="slots")
    card = models.ForeignKey("cards.Card", on_delete=models.PROTECT, related_name="decklist_slots")
    quantity = models.PositiveSmallIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["decklist", "card"], name="unique_decklist_card_slot"),
        ]

    def __str__(self) -> str:
        return f"{self.quantity}x {self.card.name}"


class Comment(models.Model):
    decklist = models.ForeignKey(Decklist, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    text_md = models.TextField()
    text_html = models.TextField(blank=True, default="")
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Comment by {self.user.username} on {self.decklist.name}"


class Review(models.Model):
    card = models.ForeignKey("cards.Card", on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    text_md = models.TextField()
    text_html = models.TextField(blank=True, default="")
    nb_votes = models.IntegerField(default=0)
    is_faq = models.BooleanField(default=False, db_index=True)
    is_question = models.BooleanField(default=False)
    votes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="voted_reviews",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-nb_votes", "-created_at"]

    def __str__(self) -> str:
        kind = "FAQ" if self.is_faq else "Review"
        return f"{kind} on {self.card.name} by {self.user.username}"


class ReviewComment(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="review_comments",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Reply by {self.user.username} on review #{self.review_id}"
