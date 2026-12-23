from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from cards.models import Card, Deck, ReviewLog
from cards.stats import current_streak, deck_progress, topic_progress, user_stats

User = get_user_model()


class StatsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("learner", password="strong-pass-123")
        self.deck = Deck.objects.create(owner=self.user, name="Python")
        self.today = timezone.localdate()

    def make_card(self, **kwargs):
        defaults = {"deck": self.deck, "question": "Q", "answer": "A"}
        defaults.update(kwargs)
        return Card.objects.create(**defaults)

    def log(self, card, grade="good", days_ago=0):
        return ReviewLog.objects.create(card=card, user=self.user, grade=grade,
                                        reviewed_on=self.today - timedelta(days=days_ago))

    def test_empty_stats_are_zero(self):
        stats = user_stats(self.user, today=self.today)
        self.assertEqual((stats["total_cards"], stats["mastery_percent"],
                          stats["accuracy_percent"], stats["streak"]), (0, 0, 0, 0))

    def test_due_and_reviewed_today_counts(self):
        card = self.make_card()
        self.make_card(question="Future", due_date=self.today + timedelta(days=2))
        self.log(card)
        stats = user_stats(self.user, today=self.today)
        self.assertEqual(stats["due_today"], 1)
        self.assertEqual(stats["reviewed_today"], 1)

    def test_mastery_needs_repetitions_and_interval(self):
        self.make_card(question="Mastered", repetitions=3, interval_days=21)
        self.make_card(question="Nearly", repetitions=3, interval_days=6)
        stats = user_stats(self.user, today=self.today)
        self.assertEqual((stats["mastered"], stats["mastery_percent"]), (1, 50))

    def test_accuracy_excludes_again(self):
        card = self.make_card()
        for grade in ["good", "easy", "hard", "again"]:
            self.log(card, grade=grade)
        self.assertEqual(user_stats(self.user, today=self.today)["accuracy_percent"], 75)

    def test_streak_counts_consecutive_days(self):
        card = self.make_card()
        for days_ago in [0, 1, 2]:
            self.log(card, days_ago=days_ago)
        self.assertEqual(current_streak(self.user, today=self.today), 3)

    def test_streak_alive_when_last_review_was_yesterday(self):
        card = self.make_card()
        for days_ago in [1, 2]:
            self.log(card, days_ago=days_ago)
        self.assertEqual(current_streak(self.user, today=self.today), 2)

    def test_streak_breaks_after_a_missed_day(self):
        card = self.make_card()
        for days_ago in [0, 2, 3]:
            self.log(card, days_ago=days_ago)
        self.assertEqual(current_streak(self.user, today=self.today), 1)

    def test_streak_zero_without_recent_reviews(self):
        card = self.make_card()
        self.log(card, days_ago=5)
        self.assertEqual(current_streak(self.user, today=self.today), 0)

    def test_deck_and_topic_progress(self):
        self.make_card(topic="OOP", repetitions=4, interval_days=30)
        self.make_card(question="Q2", topic="OOP")
        deck_row = deck_progress(self.user, today=self.today)[0]
        self.assertEqual((deck_row["total"], deck_row["mastery_percent"]), (2, 50))
        topic_row = topic_progress(self.user, today=self.today)[0]
        self.assertEqual((topic_row["topic"], topic_row["mastered"]), ("OOP", 1))

    def test_dashboard_and_progress_pages_render_stats(self):
        self.make_card()
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("dashboard")), "Day streak")
        self.assertContains(self.client.get(reverse("progress")), "By topic")
