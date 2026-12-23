from django.contrib import admin
from .models import Card, Deck, ReviewLog


@admin.register(Deck)
class DeckAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "created_at"]
    search_fields = ["name", "owner__username"]


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ["question", "deck", "topic", "due_date", "interval_days", "repetitions"]
    list_filter = ["topic", "due_date"]
    search_fields = ["question", "answer", "tags"]


@admin.register(ReviewLog)
class ReviewLogAdmin(admin.ModelAdmin):
    list_display = ["card", "user", "grade", "reviewed_on", "new_interval"]
    list_filter = ["grade", "reviewed_on"]
