from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from cards.models import Card, Deck
from cards.seed_data import PYTHON_CARDS

User = get_user_model()


class SeedAndSearchTests(TestCase):
    def test_seed_data_has_at_least_forty_cards_across_topics(self):
        self.assertGreaterEqual(len(PYTHON_CARDS), 40)
        self.assertGreaterEqual(len({topic for topic, *_ in PYTHON_CARDS}), 6)
        questions = [q for _, q, _, _ in PYTHON_CARDS]
        self.assertEqual(len(questions), len(set(questions)))

    def test_seed_command_creates_demo_user_and_deck(self):
        call_command("seed_demo", verbosity=0)
        user = User.objects.get(username="demo")
        self.assertTrue(user.check_password("demo12345"))
        deck = Deck.objects.get(owner=user, name="Python Concepts")
        self.assertEqual(deck.cards.count(), len(PYTHON_CARDS))

    def test_seed_command_is_idempotent(self):
        call_command("seed_demo", verbosity=0)
        call_command("seed_demo", verbosity=0)
        self.assertEqual(Card.objects.count(), len(PYTHON_CARDS))
        self.assertEqual(User.objects.filter(username="demo").count(), 1)

    def test_seeded_cards_are_due_and_tagged(self):
        call_command("seed_demo", verbosity=0)
        card = Card.objects.first()
        self.assertTrue(card.is_due)
        self.assertTrue(card.topic)
        self.assertTrue(card.tag_list)

    def test_demo_user_can_log_in_and_review(self):
        call_command("seed_demo", verbosity=0)
        self.assertTrue(self.client.login(username="demo", password="demo12345"))
        self.assertContains(self.client.get(reverse("review")), "card")

    def test_search_finds_cards_by_question_answer_and_tag(self):
        call_command("seed_demo", verbosity=0)
        self.client.force_login(User.objects.get(username="demo"))
        for query in ["lambda", "immutable", "decorator"]:
            response = self.client.get(reverse("search"), {"q": query})
            self.assertContains(response, "badge", msg_prefix=query)

    def test_search_never_shows_other_users_cards(self):
        owner = User.objects.create_user("owner", password="strong-pass-123")
        deck = Deck.objects.create(owner=owner, name="Private")
        Card.objects.create(deck=deck, question="Unique private question", answer="Hidden")
        self.client.force_login(User.objects.create_user("snooper", password="strong-pass-123"))
        response = self.client.get(reverse("search"), {"q": "Unique private"})
        self.assertNotContains(response, "Unique private question")

    def test_search_filters_by_topic(self):
        call_command("seed_demo", verbosity=0)
        self.client.force_login(User.objects.get(username="demo"))
        response = self.client.get(reverse("search"), {"topic": "OOP"})
        self.assertContains(response, "What is __init__")
        self.assertNotContains(response, "What does range(2, 10, 3) produce?")
