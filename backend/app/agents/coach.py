"""Pure-code Coach agent: mastery updates, labels, difficulty adaptation, and FSRS review scheduling."""

from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fsrs import Card, Rating, Scheduler

_fsrs_scheduler = Scheduler()


def mastery_label(mastery: float, attempts: int) -> Literal["weak", "developing", "strong"]:
    """Classify skill mastery per SKILL.md."""
    if mastery > 0.75 and attempts >= 5:
        return "strong"
    if mastery >= 0.4:
        return "developing"
    return "weak"


def mastery_bubbles(mastery: float) -> int:
    """Convert 0..1 mastery into 0..5 filled bubbles for the answer-sheet bubble strip."""
    clamped = max(0.0, min(1.0, mastery))
    return min(5, max(0, round(clamped * 5)))


def update_mastery(current_mastery: float, score: float) -> float:
    """Apply exponential moving average mastery update: m + 0.25 * (score - m)."""
    updated = current_mastery + 0.25 * (score - current_mastery)
    return round(max(0.0, min(1.0, updated)), 4)


def update_streaks_and_difficulty(
    difficulty: int,
    correct_streak: int,
    wrong_streak: int,
    is_correct: bool,
) -> tuple[int, int, int]:
    """Raise difficulty after 3 correct in a row, lower after 2 wrong."""
    if is_correct:
        correct_streak += 1
        wrong_streak = 0
        if correct_streak >= 3:
            difficulty = min(5, difficulty + 1)
            correct_streak = 0
    else:
        wrong_streak += 1
        correct_streak = 0
        if wrong_streak >= 2:
            difficulty = max(1, difficulty - 1)
            wrong_streak = 0
    return difficulty, correct_streak, wrong_streak


def schedule_next_review(fsrs_state: dict[str, Any] | None, score: float) -> tuple[datetime, dict[str, Any]]:
    """Compute next review timestamp and serialized FSRS card state."""
    now = datetime.now(UTC)
    try:
        card = Card.from_dict(fsrs_state) if fsrs_state else Card()
        if score >= 0.9:
            rating = Rating.Easy
        elif score >= 0.65:
            rating = Rating.Good
        elif score >= 0.35:
            rating = Rating.Hard
        else:
            rating = Rating.Again
        updated_card, _ = _fsrs_scheduler.review_card(card, rating, now)
        due = updated_card.due
        if due.tzinfo is None:
            due = due.replace(tzinfo=UTC)
        return due, updated_card.to_dict()
    except Exception:
        # Safe deterministic fallback if FSRS card state is malformed
        delta_days = 1 if score < 0.6 else (3 if score < 0.85 else 7)
        return now + timedelta(days=delta_days), {}
