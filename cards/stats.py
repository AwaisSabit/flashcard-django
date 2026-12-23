from datetime import timedelta
from django.db.models import Count, Q
from django.utils import timezone
from .models import Card, Deck, ReviewLog


def current_streak(user, today=None):
    today = today or timezone.localdate()
    days = set(ReviewLog.objects.filter(user=user).values_list("reviewed_on", flat=True).distinct())
    if not days:
        return 0
    # A streak stays alive if the last review was today or yesterday.
    cursor = today if today in days else today - timedelta(days=1)
    if cursor not in days:
        return 0
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def user_stats(user, today=None):
    today = today or timezone.localdate()
    cards = Card.objects.filter(deck__owner=user)
    total = cards.count()
    mastered = cards.filter(repetitions__gte=3, interval_days__gte=21).count()
    logs = ReviewLog.objects.filter(user=user)
    total_reviews = logs.count()
    correct = logs.exclude(grade=ReviewLog.Grade.AGAIN).count()
    return {
        "total_decks": Deck.objects.filter(owner=user).count(),
        "total_cards": total,
        "due_today": cards.filter(due_date__lte=today).count(),
        "reviewed_today": logs.filter(reviewed_on=today).count(),
        "total_reviews": total_reviews,
        "mastered": mastered,
        "mastery_percent": round(100 * mastered / total) if total else 0,
        "accuracy_percent": round(100 * correct / total_reviews) if total_reviews else 0,
        "streak": current_streak(user, today=today),
    }


def deck_progress(user, today=None):
    today = today or timezone.localdate()
    rows = []
    for deck in Deck.objects.filter(owner=user).annotate(total=Count("cards")):
        cards = deck.cards.all()
        mastered = cards.filter(repetitions__gte=3, interval_days__gte=21).count()
        rows.append({"deck": deck, "total": deck.total,
                     "due": cards.filter(due_date__lte=today).count(),
                     "mastered": mastered,
                     "mastery_percent": round(100 * mastered / deck.total) if deck.total else 0})
    return rows


def topic_progress(user, today=None):
    today = today or timezone.localdate()
    grouped = (Card.objects.filter(deck__owner=user)
               .values("topic")
               .annotate(total=Count("id"),
                         due=Count("id", filter=Q(due_date__lte=today)),
                         mastered=Count("id", filter=Q(repetitions__gte=3, interval_days__gte=21)))
               .order_by("topic"))
    rows = []
    for row in grouped:
        row = dict(row)
        row["topic"] = row["topic"] or "Uncategorised"
        row["mastery_percent"] = round(100 * row["mastered"] / row["total"]) if row["total"] else 0
        rows.append(row)
    return rows
