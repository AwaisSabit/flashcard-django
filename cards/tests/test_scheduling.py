from datetime import date, timedelta
from django.test import SimpleTestCase
from cards.scheduling import GRADE_QUALITY, MIN_EASE, schedule, updated_ease

TODAY = date(2026, 12, 23)


class SchedulingTests(SimpleTestCase):
    def test_grade_mapping(self):
        self.assertEqual(GRADE_QUALITY, {"again": 1, "hard": 3, "good": 4, "easy": 5})

    def test_first_good_gives_one_day(self):
        r = schedule(2.5, 0, 0, "good", today=TODAY)
        self.assertEqual((r.interval_days, r.repetitions), (1, 1))
        self.assertEqual(r.due_date, TODAY + timedelta(days=1))

    def test_second_good_gives_six_days(self):
        r = schedule(2.5, 1, 1, "good", today=TODAY)
        self.assertEqual((r.interval_days, r.repetitions), (6, 2))

    def test_third_good_multiplies_by_ease(self):
        r = schedule(2.5, 6, 2, "good", today=TODAY)
        self.assertEqual(r.interval_days, 15)
        self.assertEqual(r.repetitions, 3)

    def test_again_resets_repetitions(self):
        r = schedule(2.5, 30, 5, "again", today=TODAY)
        self.assertEqual((r.interval_days, r.repetitions), (1, 0))

    def test_again_lowers_ease(self):
        self.assertLess(schedule(2.5, 6, 2, "again", today=TODAY).ease_factor, 2.5)

    def test_easy_raises_ease(self):
        self.assertGreater(schedule(2.5, 6, 2, "easy", today=TODAY).ease_factor, 2.5)

    def test_good_keeps_ease_steady(self):
        self.assertAlmostEqual(schedule(2.5, 6, 2, "good", today=TODAY).ease_factor, 2.5)

    def test_hard_lowers_ease_slightly_but_progresses(self):
        r = schedule(2.5, 6, 2, "hard", today=TODAY)
        self.assertLess(r.ease_factor, 2.5)
        self.assertEqual(r.repetitions, 3)
        self.assertGreater(r.interval_days, 6)

    def test_ease_never_below_floor(self):
        ease = 1.35
        for _ in range(10):
            ease = updated_ease(ease, 1)
        self.assertEqual(ease, MIN_EASE)

    def test_easy_interval_longer_than_hard(self):
        easy = schedule(2.5, 10, 3, "easy", today=TODAY)
        hard = schedule(2.5, 10, 3, "hard", today=TODAY)
        self.assertGreater(easy.interval_days, hard.interval_days)

    def test_unknown_grade_rejected(self):
        with self.assertRaises(ValueError):
            schedule(2.5, 0, 0, "perfect", today=TODAY)

    def test_due_date_matches_interval(self):
        r = schedule(2.6, 20, 4, "good", today=TODAY)
        self.assertEqual(r.due_date, TODAY + timedelta(days=r.interval_days))
