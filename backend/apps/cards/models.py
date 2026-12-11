"""Modern Marvel Champions card catalog & Custom Content data models."""

from __future__ import annotations

import re

from django.conf import settings
from django.db import models


def slug_segment(value: str) -> str:
    """Normalize a string into a safe lowercase identifier segment for custom codes."""
    cleaned = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return cleaned or "custom"


def make_custom_pack_code(creator_username: str, pack_slug: str) -> str:
    """Build a collision-free pack code namespaced to the creator."""
    return f"cc_{slug_segment(creator_username)}_{slug_segment(pack_slug)}"


def make_custom_card_code(pack_code: str, position: int, suffix: str = "") -> str:
    """Build a collision-free custom card code under a namespaced custom pack."""
    base = f"{pack_code}_{position:03d}"
    return f"{base}{suffix.lower()}" if suffix else base


class Faction(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)
    is_primary = models.BooleanField(default=True)
    color = models.CharField(max_length=16, blank=True, default="")

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class CardType(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class SubType(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class PackType(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class CardSetType(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=128)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class PackStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    ARCHIVED = "archived", "Archived"


class Pack(models.Model):
    code = models.CharField(max_length=128, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    pack_type = models.ForeignKey(
        PackType,
        on_delete=models.PROTECT,
        related_name="packs",
        null=True,
        blank=True,
    )
    position = models.SmallIntegerField(default=0)
    size = models.SmallIntegerField(default=0)
    wave = models.SmallIntegerField(null=True, blank=True)
    legacy = models.BooleanField(
        default=False,
        help_text="True if rotated out of Current format into Legacy format.",
    )
    cgdb_id = models.SmallIntegerField(null=True, blank=True)
    date_release = models.DateField(null=True, blank=True)

    # Custom Content ownership & moderation
    is_official = models.BooleanField(default=True, db_index=True)
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_packs",
    )
    status = models.CharField(
        max_length=16,
        choices=PackStatus.choices,
        default=PackStatus.PUBLISHED,
        db_index=True,
    )
    is_curated = models.BooleanField(
        default=False,
        help_text="Admin-verified / featured custom content pack.",
    )
    description = models.TextField(blank=True, default="")
    version = models.CharField(max_length=32, blank=True, default="1.0.0")
    source_url = models.URLField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["is_official", "position", "date_release", "name"]
        indexes = [
            models.Index(fields=["is_official", "status"]),
            models.Index(fields=["legacy"]),
        ]

    def __str__(self) -> str:
        prefix = "" if self.is_official else "[Custom] "
        return f"{prefix}{self.name} ({self.code})"


class CardSet(models.Model):
    code = models.CharField(max_length=128, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    cardset_type = models.ForeignKey(
        CardSetType,
        on_delete=models.PROTECT,
        related_name="cardsets",
        null=True,
        blank=True,
    )
    parent_code = models.CharField(
        max_length=128,
        blank=True,
        default="",
        help_text="Parent hero/villain set code (used for special hero side decks & linked sets).",
    )
    is_official = models.BooleanField(default=True)
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_cardsets",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Card(models.Model):
    # Identity & relations
    code = models.CharField(max_length=128, unique=True, db_index=True)
    pack = models.ForeignKey(Pack, on_delete=models.CASCADE, related_name="cards")
    card_set = models.ForeignKey(
        CardSet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cards",
    )
    type = models.ForeignKey(CardType, on_delete=models.PROTECT, related_name="cards")
    subtype = models.ForeignKey(
        SubType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cards",
    )
    faction = models.ForeignKey(Faction, on_delete=models.PROTECT, related_name="cards")
    faction2 = models.ForeignKey(
        Faction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="secondary_cards",
    )
    linked_to = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="linked_from",
        help_text="Back/linked card (e.g. Hero <-> Alter-Ego or double-sided cards).",
    )
    duplicate_of = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="duplicates",
        help_text="Canonical original card if this entry is a reprint.",
    )

    position = models.SmallIntegerField(default=0)
    set_position = models.SmallIntegerField(null=True, blank=True)
    quantity = models.SmallIntegerField(default=1)
    deck_limit = models.SmallIntegerField(null=True, blank=True)

    # Names & text
    name = models.CharField(max_length=255, db_index=True)
    subname = models.CharField(max_length=255, blank=True, default="")
    traits = models.CharField(max_length=255, blank=True, default="", db_index=True)
    text = models.TextField(blank=True, default="")
    flavor = models.TextField(blank=True, default="")
    errata = models.TextField(blank=True, default="")
    illustrator = models.CharField(max_length=255, blank=True, default="")

    # Double-sided back face (inline text for single-entry double-sided cards)
    double_sided = models.BooleanField(default=False)
    back_name = models.CharField(max_length=255, blank=True, default="")
    back_text = models.TextField(blank=True, default="")
    back_flavor = models.TextField(blank=True, default="")

    # Costs & printed resources
    cost = models.SmallIntegerField(null=True, blank=True)
    cost_per_hero = models.BooleanField(default=False)
    cost_star = models.BooleanField(default=False)
    resource_physical = models.SmallIntegerField(null=True, blank=True)
    resource_mental = models.SmallIntegerField(null=True, blank=True)
    resource_energy = models.SmallIntegerField(null=True, blank=True)
    resource_wild = models.SmallIntegerField(null=True, blank=True)

    # Hero / Ally / Villain stats
    hand_size = models.SmallIntegerField(null=True, blank=True)
    health = models.SmallIntegerField(null=True, blank=True)
    health_per_hero = models.BooleanField(default=False)
    health_per_group = models.BooleanField(default=False)
    health_star = models.BooleanField(default=False)

    thwart = models.SmallIntegerField(null=True, blank=True)
    thwart_cost = models.SmallIntegerField(null=True, blank=True)
    thwart_star = models.BooleanField(default=False)

    attack = models.SmallIntegerField(null=True, blank=True)
    attack_cost = models.SmallIntegerField(null=True, blank=True)
    attack_star = models.BooleanField(default=False)

    defense = models.SmallIntegerField(null=True, blank=True)
    defense_cost = models.SmallIntegerField(null=True, blank=True)
    defense_star = models.BooleanField(default=False)

    recover = models.SmallIntegerField(null=True, blank=True)
    recover_cost = models.SmallIntegerField(null=True, blank=True)
    recover_star = models.BooleanField(default=False)

    scheme = models.SmallIntegerField(null=True, blank=True)
    scheme_star = models.BooleanField(default=False)

    boost = models.SmallIntegerField(null=True, blank=True)
    boost_star = models.BooleanField(default=False)
    boost_text = models.TextField(blank=True, default="")

    # Main & Side Scheme threat fields
    stage = models.CharField(max_length=16, blank=True, default="")
    base_threat = models.SmallIntegerField(null=True, blank=True)
    base_threat_fixed = models.BooleanField(default=False)
    base_threat_per_group = models.BooleanField(default=False)
    base_threat_star = models.BooleanField(default=False)

    escalation_threat = models.SmallIntegerField(null=True, blank=True)
    escalation_threat_fixed = models.BooleanField(default=False)
    escalation_threat_star = models.BooleanField(default=False)

    threat = models.SmallIntegerField(null=True, blank=True)
    threat_fixed = models.BooleanField(default=False)
    threat_per_group = models.BooleanField(default=False)
    threat_star = models.BooleanField(default=False)

    scheme_crisis = models.SmallIntegerField(null=True, blank=True)
    scheme_acceleration = models.SmallIntegerField(null=True, blank=True)
    scheme_amplify = models.SmallIntegerField(null=True, blank=True)
    scheme_hazard = models.SmallIntegerField(null=True, blank=True)

    # Flags & external IDs
    is_unique = models.BooleanField(default=False)
    hidden = models.BooleanField(default=False)
    permanent = models.BooleanField(default=False)
    octgn_id = models.CharField(max_length=128, blank=True, default="")

    # Flexible data-driven deckbuilding rules & metadata (JSONB on Postgres)
    deck_requirements = models.JSONField(null=True, blank=True)
    deck_options = models.JSONField(null=True, blank=True)
    restrictions = models.JSONField(null=True, blank=True)
    meta = models.JSONField(null=True, blank=True)

    # Local filesystem media (official synced images or creator-uploaded custom card art)
    image = models.ImageField(upload_to="cards/", null=True, blank=True)
    back_image = models.ImageField(upload_to="cards/", null=True, blank=True)

    # Custom Content ownership
    is_official = models.BooleanField(default=True, db_index=True)
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_cards",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["pack__position", "position", "code"]
        indexes = [
            models.Index(fields=["pack", "position"]),
            models.Index(fields=["faction", "type"]),
            models.Index(fields=["is_official", "hidden"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Taboo(models.Model):
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    date_start = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=False)
    cards = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-date_start", "code"]

    def __str__(self) -> str:
        return self.name
