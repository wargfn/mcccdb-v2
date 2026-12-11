from django.contrib import admin

from apps.social.models import Comment, Decklist, DecklistSlot, Review, ReviewComment


class DecklistSlotInline(admin.TabularInline):
    model = DecklistSlot
    extra = 0
    raw_id_fields = ("card",)


@admin.register(Decklist)
class DecklistAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "user",
        "hero",
        "nb_votes",
        "nb_favorites",
        "nb_comments",
        "popularity_score",
        "created_at",
    )
    search_fields = ("name", "user__username", "hero__name")
    raw_id_fields = ("user", "hero", "last_pack", "source_deck", "precedent")
    inlines = [DecklistSlotInline]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("decklist", "user", "is_hidden", "created_at")
    list_filter = ("is_hidden",)
    raw_id_fields = ("decklist", "user")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("card", "user", "is_faq", "is_question", "nb_votes", "created_at")
    list_filter = ("is_faq", "is_question")
    raw_id_fields = ("card", "user")


@admin.register(ReviewComment)
class ReviewCommentAdmin(admin.ModelAdmin):
    list_display = ("review", "user", "created_at")
    raw_id_fields = ("review", "user")
