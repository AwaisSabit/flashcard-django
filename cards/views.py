from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import CardForm, DeckForm, RegisterForm
from .models import Card, Deck, ReviewLog
from .scheduling import GRADE_QUALITY, apply_grade
from .stats import deck_progress, topic_progress, user_stats


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome. Create your first deck to begin.")
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


@login_required
def dashboard(request):
    return render(request, "cards/dashboard.html", {
        "stats": user_stats(request.user),
        "decks": deck_progress(request.user),
        "topics": topic_progress(request.user),
    })


@login_required
def deck_list(request):
    return render(request, "cards/deck_list.html", {"decks": deck_progress(request.user)})


@login_required
def deck_create(request):
    form = DeckForm(request.POST or None, owner=request.user)
    if request.method == "POST" and form.is_valid():
        deck = form.save(commit=False)
        deck.owner = request.user
        deck.save()
        messages.success(request, "Deck created.")
        return redirect("deck_detail", pk=deck.pk)
    return render(request, "cards/deck_form.html", {"form": form, "title": "New deck"})


def own_deck(request, pk):
    return get_object_or_404(Deck, pk=pk, owner=request.user)


@login_required
def deck_detail(request, pk):
    deck = own_deck(request, pk)
    cards = deck.cards.all()
    query = request.GET.get("q", "").strip()
    topic = request.GET.get("topic", "").strip()
    if query:
        cards = cards.filter(Q(question__icontains=query) | Q(answer__icontains=query) | Q(tags__icontains=query))
    if topic:
        cards = cards.filter(topic=topic)
    topics = deck.cards.exclude(topic="").values_list("topic", flat=True).distinct().order_by("topic")
    return render(request, "cards/deck_detail.html",
                  {"deck": deck, "cards": cards, "query": query, "topic": topic, "topics": topics})


@login_required
def deck_update(request, pk):
    deck = own_deck(request, pk)
    form = DeckForm(request.POST or None, instance=deck, owner=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Deck updated.")
        return redirect("deck_detail", pk=deck.pk)
    return render(request, "cards/deck_form.html", {"form": form, "title": "Edit deck"})


@login_required
def deck_delete(request, pk):
    deck = own_deck(request, pk)
    if request.method == "POST":
        deck.delete()
        messages.success(request, "Deck deleted.")
        return redirect("deck_list")
    return render(request, "cards/confirm_delete.html", {"object": deck, "kind": "deck"})


@login_required
def card_create(request, deck_pk):
    deck = own_deck(request, deck_pk)
    form = CardForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        card = form.save(commit=False)
        card.deck = deck
        card.save()
        messages.success(request, "Card added. It is due today.")
        return redirect("deck_detail", pk=deck.pk)
    return render(request, "cards/card_form.html", {"form": form, "deck": deck, "title": "New card"})


def own_card(request, pk):
    return get_object_or_404(Card.objects.select_related("deck"), pk=pk, deck__owner=request.user)


@login_required
def card_update(request, pk):
    card = own_card(request, pk)
    form = CardForm(request.POST or None, instance=card)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Card updated.")
        return redirect("deck_detail", pk=card.deck.pk)
    return render(request, "cards/card_form.html", {"form": form, "deck": card.deck, "title": "Edit card"})


@login_required
def card_delete(request, pk):
    card = own_card(request, pk)
    deck_pk = card.deck.pk
    if request.method == "POST":
        card.delete()
        messages.success(request, "Card deleted.")
        return redirect("deck_detail", pk=deck_pk)
    return render(request, "cards/confirm_delete.html", {"object": card, "kind": "card"})


@login_required
def search_cards(request):
    query = request.GET.get("q", "").strip()
    topic = request.GET.get("topic", "").strip()
    cards = Card.objects.filter(deck__owner=request.user).select_related("deck")
    if query:
        cards = cards.filter(Q(question__icontains=query) | Q(answer__icontains=query) | Q(tags__icontains=query))
    if topic:
        cards = cards.filter(topic=topic)
    topics = (Card.objects.filter(deck__owner=request.user).exclude(topic="")
              .values_list("topic", flat=True).distinct().order_by("topic"))
    return render(request, "cards/search.html",
                  {"cards": cards, "query": query, "topic": topic, "topics": topics})


@login_required
def review(request, deck_pk=None):
    today = timezone.localdate()
    queue = Card.objects.filter(deck__owner=request.user, due_date__lte=today).select_related("deck")
    deck = None
    if deck_pk is not None:
        deck = own_deck(request, deck_pk)
        queue = queue.filter(deck=deck)
    card = queue.first()
    remaining = queue.count()
    return render(request, "cards/review.html",
                  {"card": card, "deck": deck, "remaining": remaining, "grades": list(GRADE_QUALITY)})


@login_required
@require_POST
def grade_card(request, pk):
    card = own_card(request, pk)
    grade = request.POST.get("grade", "")
    if grade not in GRADE_QUALITY:
        messages.error(request, "Choose Again, Hard, Good or Easy.")
        return redirect("review")
    previous = card.interval_days
    result = apply_grade(card, grade, today=timezone.localdate())
    card.last_reviewed_at = timezone.now()
    card.save()
    ReviewLog.objects.create(card=card, user=request.user, grade=grade,
                             previous_interval=previous, new_interval=result.interval_days,
                             ease_factor_after=result.ease_factor)
    messages.success(request, f"Next review in {result.interval_days} day(s).")
    deck_pk = request.POST.get("deck_pk")
    if deck_pk:
        return redirect("review_deck", deck_pk=deck_pk)
    return redirect("review")


@login_required
def progress(request):
    return render(request, "cards/progress.html", {
        "stats": user_stats(request.user),
        "decks": deck_progress(request.user),
        "topics": topic_progress(request.user),
    })
