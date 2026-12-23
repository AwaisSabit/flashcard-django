from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from cards.models import Card, Deck

User = get_user_model()


class DeckCardTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="strong-pass-123")
        self.other = User.objects.create_user("other", password="strong-pass-123")
        self.deck = Deck.objects.create(owner=self.owner, name="Python")
        self.card = Card.objects.create(deck=self.deck, question="What is a list?",
                                        answer="A mutable sequence.", topic="Data types", tags="list,mutable")
        self.client.force_login(self.owner)

    def test_create_deck_assigns_owner(self):
        self.client.post(reverse("deck_create"), {"name": "Django", "description": "Web basics"})
        deck = Deck.objects.get(name="Django")
        self.assertEqual(deck.owner, self.owner)

    def test_duplicate_deck_name_rejected_for_same_owner(self):
        response = self.client.post(reverse("deck_create"), {"name": "python"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Deck.objects.filter(owner=self.owner).count(), 1)

    def test_same_deck_name_allowed_for_another_user(self):
        self.client.force_login(self.other)
        self.client.post(reverse("deck_create"), {"name": "Python"})
        self.assertTrue(Deck.objects.filter(owner=self.other, name="Python").exists())

    def test_deck_list_shows_only_own_decks(self):
        Deck.objects.create(owner=self.other, name="Secret deck")
        response = self.client.get(reverse("deck_list"))
        self.assertContains(response, "Python")
        self.assertNotContains(response, "Secret deck")

    def test_other_users_deck_detail_is_404(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("deck_detail", args=[self.deck.pk])).status_code, 404)

    def test_other_users_deck_edit_and_delete_are_404(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("deck_update", args=[self.deck.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("deck_delete", args=[self.deck.pk])).status_code, 404)
        self.assertTrue(Deck.objects.filter(pk=self.deck.pk).exists())

    def test_create_card_in_own_deck(self):
        self.client.post(reverse("card_create", args=[self.deck.pk]),
                         {"question": "What is a dict?", "answer": "Key value pairs.",
                          "topic": "Data types", "tags": "dict"})
        self.assertTrue(Card.objects.filter(question="What is a dict?").exists())

    def test_cannot_add_card_to_other_users_deck(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse("card_create", args=[self.deck.pk]),
                                    {"question": "Sneaky", "answer": "No"})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Card.objects.filter(question="Sneaky").exists())

    def test_update_and_delete_own_card(self):
        self.client.post(reverse("card_update", args=[self.card.pk]),
                         {"question": "What is a list really?", "answer": "Mutable sequence.",
                          "topic": "Data types", "tags": "list"})
        self.card.refresh_from_db()
        self.assertEqual(self.card.question, "What is a list really?")
        self.client.post(reverse("card_delete", args=[self.card.pk]))
        self.assertFalse(Card.objects.filter(pk=self.card.pk).exists())

    def test_other_users_card_is_404(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("card_update", args=[self.card.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("card_delete", args=[self.card.pk])).status_code, 404)

    def test_delete_deck_removes_its_cards(self):
        self.client.post(reverse("deck_delete", args=[self.deck.pk]))
        self.assertFalse(Card.objects.filter(pk=self.card.pk).exists())

    def test_card_tag_list_and_due_flag(self):
        self.assertEqual(self.card.tag_list, ["list", "mutable"])
        self.assertTrue(self.card.is_due)

    def test_deck_detail_filters_by_topic(self):
        Card.objects.create(deck=self.deck, question="What is a class?", answer="A blueprint.", topic="OOP")
        response = self.client.get(reverse("deck_detail", args=[self.deck.pk]), {"topic": "OOP"})
        self.assertContains(response, "What is a class?")
        self.assertNotContains(response, "What is a list?")

    def test_deck_detail_search_matches_answer_and_tags(self):
        response = self.client.get(reverse("deck_detail", args=[self.deck.pk]), {"q": "mutable"})
        self.assertContains(response, "What is a list?")
