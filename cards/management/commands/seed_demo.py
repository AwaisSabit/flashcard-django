from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from cards.models import Card, Deck
from cards.seed_data import PYTHON_CARDS


class Command(BaseCommand):
    help = "Create the demo user and the Python Concepts deck (safe to run again)."

    def handle(self, *args, **options):
        user_model = get_user_model()
        user, created = user_model.objects.get_or_create(username="demo")
        if created:
            user.set_password("demo12345")
            user.save()
        deck, _ = Deck.objects.get_or_create(
            owner=user, name="Python Concepts",
            defaults={"description": "Core Python ideas for quick daily revision."})
        added = 0
        for topic, question, answer, tags in PYTHON_CARDS:
            _, was_created = Card.objects.get_or_create(
                deck=deck, question=question,
                defaults={"answer": answer, "topic": topic, "tags": tags})
            added += int(was_created)
        self.stdout.write(self.style.SUCCESS(
            f"Demo user 'demo' ready. Deck '{deck.name}' has {deck.cards.count()} cards ({added} newly added)."))
