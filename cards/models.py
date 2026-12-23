from django.conf import settings
from django.db import models
from django.utils import timezone


class Deck(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="decks")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["owner", "name"], name="unique_deck_name_per_owner")]

    def __str__(self):
        return self.name


class Card(models.Model):
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name="cards")
    question = models.TextField()
    answer = models.TextField()
    topic = models.CharField(max_length=80, blank=True, db_index=True)
    tags = models.CharField(max_length=200, blank=True, help_text="Comma separated tags")
    ease_factor = models.FloatField(default=2.5)
    interval_days = models.PositiveIntegerField(default=0)
    repetitions = models.PositiveIntegerField(default=0)
    due_date = models.DateField(default=timezone.localdate, db_index=True)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_date", "id"]

    def __str__(self):
        return self.question[:60]

    @property
    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    @property
    def is_due(self):
        return self.due_date <= timezone.localdate()

    @property
    def is_mastered(self):
        return self.repetitions >= 3 and self.interval_days >= 21


class ReviewLog(models.Model):
    class Grade(models.TextChoices):
        AGAIN = "again", "Again"
        HARD = "hard", "Hard"
        GOOD = "good", "Good"
        EASY = "easy", "Easy"

    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="review_logs")
    grade = models.CharField(max_length=10, choices=Grade.choices)
    previous_interval = models.PositiveIntegerField(default=0)
    new_interval = models.PositiveIntegerField(default=0)
    ease_factor_after = models.FloatField(default=2.5)
    reviewed_on = models.DateField(default=timezone.localdate, db_index=True)
    reviewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-reviewed_at"]

    def __str__(self):
        return f"{self.card_id} {self.grade} on {self.reviewed_on}"
