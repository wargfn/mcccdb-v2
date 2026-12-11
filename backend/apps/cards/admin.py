from django.contrib import admin

from apps.cards.models import (
    Card,
    CardSet,
    CardSetType,
    CardType,
    Faction,
    Pack,
    PackType,
    SubType,
    Taboo,
)


@admin.register(Faction)
class FactionAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_primary", "color")
    search_fields = ("code", "name")


@admin.register(CardType)
class CardTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(SubType)
class SubTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(PackType)
class PackTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(CardSetType)
class CardSetTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(Pack)
class PackAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "pack_type",
        "is_official",
        "status",
        "is_curated",
        "creator",
        "wave",
        "legacy",
        "date_release",
    )
    list_filter = ("is_official", "status", "is_curated", "legacy", "pack_type")
    search_fields = ("code", "name", "creator__username")
    raw_id_fields = ("creator",)


@admin.register(CardSet)
class CardSetAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "cardset_type", "parent_code", "is_official", "creator")
    list_filter = ("is_official", "cardset_type")
    search_fields = ("code", "name", "parent_code")


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "pack",
        "faction",
        "type",
        "cost",
        "is_official",
        "hidden",
    )
    list_filter = ("is_official", "hidden", "faction", "type", "pack__legacy")
    search_fields = ("code", "name", "subname", "traits", "text")
    raw_id_fields = ("pack", "card_set", "linked_to", "duplicate_of", "creator")


@admin.register(Taboo)
class TabooAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "date_start", "active")
    list_filter = ("active",)
