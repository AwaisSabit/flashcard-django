# Flashcard Learning App

A spaced-repetition flashcard app for revising Python concepts, built with
Django and server-rendered templates. Each learner keeps private decks, reviews
the cards that are due, grades recall honestly, and lets an SM-2 style
scheduler decide when every card comes back.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## Features

- Register, log in and log out with Django authentication
- Private decks: create, edit and delete your own decks only — another
  learner's deck or card returns a 404, never their data
- Cards with question, answer, topic and comma-separated tags
- Review session: due-card queue (all decks or one deck), show-answer reveal,
  then grade Again, Hard, Good or Easy
- SM-2 style scheduling: ease factor (floor 1.3), growing intervals
  (1 day, 6 days, then interval × ease), repetitions reset on Again
- Dashboard with cards due, reviewed today, day streak, mastery percentage
  and review accuracy
- Progress page broken down by deck and by topic (mastery means at least
  3 successful repetitions and a 21-day interval)
- Search and topic filtering across your own cards, and inside a deck
- Seeded "Python Concepts" deck with 48 quality cards across nine topics:
  data types, strings, lists and dicts, control flow, functions, OOP,
  errors, modules and files, and advanced topics
- Django admin for decks, cards and review logs
- Clean local CSS with no external CDN dependence

## Setup

Requires Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Then open <http://127.0.0.1:8000/>.

The seed command is safe to run again; it will not duplicate the deck or cards.

## Demo login

Created by `python manage.py seed_demo` (demo only — do not reuse this
password anywhere real):

- Username: `demo`
- Password: `demo12345`

You can also register your own account from the Register page.

## How scheduling works

Grades map to SM-2 quality scores: Again = 1, Hard = 3, Good = 4, Easy = 5.
A quality below 3 resets repetitions and brings the card back tomorrow.
Otherwise the interval grows from 1 day to 6 days, then multiplies by the
card's ease factor, which itself rises on Easy, holds on Good and falls on
Hard or Again, never below 1.3. The maths lives in `cards/scheduling.py`
and is covered by unit tests.

## Tests

```bash
python manage.py test
```

63 tests cover the scheduling maths, authentication, deck and card CRUD,
owner isolation, review grading and queue behaviour, streaks, mastery and
accuracy statistics, the seed command, and search.

## Configuration

`DJANGO_SECRET_KEY`, `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS` are read from
the environment (see `.env.example`). The built-in secret key fallback is
dev-only; set a real one before any deployment. Local development uses SQLite.

## Honest limits

- No browser visual check was done during development; pages were verified
  through Django tests and by requesting them from the dev server.
- Scheduling is day-granular: an Again card returns tomorrow, not later in
  the same session, and there is no per-session re-queue of failed cards.
- Cards are plain text; there is no image, audio or rich-text support, and
  decks cannot be shared or imported/exported yet.
- SQLite and the dev server are for local use; a real deployment needs a
  production database, static file serving and a proper secret key.
