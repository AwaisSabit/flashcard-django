"""SM-2 style spaced repetition scheduling.

Grades map to SM-2 quality scores: Again=1, Hard=3, Good=4, Easy=5.
A quality below 3 resets repetitions. Otherwise intervals grow as
1 day, then 6 days, then previous interval multiplied by the ease factor.
The ease factor follows the classic SM-2 update and never drops below 1.3.
"""
from dataclasses import dataclass
from datetime import date, timedelta

GRADE_QUALITY = {"again": 1, "hard": 3, "good": 4, "easy": 5}
MIN_EASE = 1.3


@dataclass
class ScheduleResult:
    ease_factor: float
    interval_days: int
    repetitions: int
    due_date: date


def updated_ease(ease_factor, quality):
    ease = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    return max(MIN_EASE, round(ease, 4))


def schedule(ease_factor, interval_days, repetitions, grade, today=None):
    if grade not in GRADE_QUALITY:
        raise ValueError(f"Unknown grade: {grade}")
    today = today or date.today()
    quality = GRADE_QUALITY[grade]
    ease = updated_ease(ease_factor, quality)
    if quality < 3:
        new_repetitions = 0
        new_interval = 1
    else:
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = max(1, round(interval_days * ease))
        new_repetitions = repetitions + 1
    return ScheduleResult(ease, new_interval, new_repetitions, today + timedelta(days=new_interval))


def apply_grade(card, grade, today=None):
    """Apply a grade to a Card instance in memory and return the result."""
    result = schedule(card.ease_factor, card.interval_days, card.repetitions, grade, today=today)
    card.ease_factor = result.ease_factor
    card.interval_days = result.interval_days
    card.repetitions = result.repetitions
    card.due_date = result.due_date
    return result
