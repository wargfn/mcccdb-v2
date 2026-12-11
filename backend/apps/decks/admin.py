from django.contrib import admin

from apps.decks.models import Deck, DeckChange, DeckSlot


class DeckSlotInline(admin.TabularInline):
    model = DeckSlot
    extra = 0
    raw_id_fields = ("card",)


@admin.register(Deck)
class DeckAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "hero", "version", "ignore_validation_warnings", "updated_at")
    list_filter = ("ignore_validation_warnings",)
    search_fields = ("name", "user__username", "hero__name")
    raw_id_fields = ("user", "hero", "last_pack", "parent_decklist")
    inlines = [DeckSlotInline]


@admin.register(DeckChange)
class DeckChangeAdmin(admin.ModelAdmin):
    list_display = ("deck", "version", "is_saved", "created_at")
    raw_id_fields = ("deck",)
