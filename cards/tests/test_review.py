from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from cards.models import Card, Deck, ReviewLog

User = get_user_model()


class ReviewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("learner", password="strong-pass-123")
        self.other = User.objects.create_user("other", password="strong-pass-123")
        self.deck = Deck.objects.create(owner=self.user, name="Python")
        self.card = Card.objects.create(deck=self.deck, question="Q1", answer="A1")
        self.client.force_login(self.user)

    def grade(self, grade, card=None):
        card = card or self.card
        return self.client.post(reverse("grade_card", args=[card.pk]), {"grade": grade})

    def test_review_shows_due_card_with_answer_and_grades(self):
        response = self.client.get(reverse("review"))
        self.assertContains(response, "Q1")
        self.assertContains(response, "Show answer")
        for label in ["Again", "Hard", "Good", "Easy"]:
            self.assertContains(response, label)

    def test_future_card_not_in_queue(self):
        self.card.due_date = timezone.localdate() + timedelta(days=3)
        self.card.save()
        self.assertContains(self.client.get(reverse("review")), "All caught up")

    def test_good_grade_schedules_tomorrow_and_logs(self):
        self.grade("good")
        self.card.refresh_from_db()
        self.assertEqual(self.card.interval_days, 1)
        self.assertEqual(self.card.repetitions, 1)
        self.assertEqual(self.card.due_date, timezone.localdate() + timedelta(days=1))
        log = ReviewLog.objects.get()
        self.assertEqual((log.grade, log.new_interval), ("good", 1))

    def test_again_resets_a_mature_card(self):
        self.card.interval_days = 30
        self.card.repetitions = 5
        self.card.save()
        self.grade("again")
        self.card.refresh_from_db()
        self.assertEqual((self.card.interval_days, self.card.repetitions), (1, 0))

    def test_easy_grows_interval_more_than_good(self):
        other_card = Card.objects.create(deck=self.deck, question="Q2", answer="A2",
                                         interval_days=10, repetitions=3)
        self.card.interval_days = 10
        self.card.repetitions = 3
        self.card.save()
        self.grade("easy")
        self.grade("good", card=other_card)
        self.card.refresh_from_db(); other_card.refresh_from_db()
        self.assertGreater(self.card.interval_days, other_card.interval_days)

    def test_invalid_grade_changes_nothing(self):
        self.grade("perfect")
        self.card.refresh_from_db()
        self.assertEqual(self.card.repetitions, 0)
        self.assertEqual(ReviewLog.objects.count(), 0)

    def test_cannot_grade_other_users_card(self):
        self.client.force_login(self.other)
        response = self.grade("good")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(ReviewLog.objects.count(), 0)

    def test_grade_requires_post(self):
        self.assertEqual(self.client.get(reverse("grade_card", args=[self.card.pk])).status_code, 405)

    def test_deck_review_only_queues_that_deck(self):
        second = Deck.objects.create(owner=self.user, name="Django")
        Card.objects.create(deck=second, question="Django Q", answer="Django A")
        response = self.client.get(reverse("review_deck", args=[second.pk]))
        self.assertContains(response, "Django Q")
        self.assertNotContains(response, "Q1")

    def test_grading_advances_queue_to_next_card(self):
        Card.objects.create(deck=self.deck, question="Q2", answer="A2")
        response = self.grade("good")
        self.assertRedirects(response, reverse("review"))
        self.assertContains(self.client.get(reverse("review")), "Q2")
