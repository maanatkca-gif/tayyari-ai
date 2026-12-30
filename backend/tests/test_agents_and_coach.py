"""Unit tests for Coach, Verifier, Planner, and SSRF protection."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from app.agents.coach import (
    mastery_bubbles,
    mastery_label,
    schedule_next_review,
    update_mastery,
    update_streaks_and_difficulty,
)
from app.agents.planner import clamp_daily_minutes
from app.agents.verifier import verify_questions
from app.core.security import SSRFBlockedError, validate_public_url
from app.schemas.agents import GeneratedQuestion, StudyPlanDay, VerifierOutput, VerifierResultItem


def test_coach_mastery_formula_and_labels():
    m = update_mastery(0.4, 1.0)
    assert m == pytest.approx(0.55)
    assert mastery_label(0.39, 10) == "weak"
    assert mastery_label(0.60, 2) == "developing"
    assert mastery_label(0.80, 4) == "developing"  # < 5 attempts
    assert mastery_label(0.80, 5) == "strong"
    assert mastery_bubbles(0.0) == 0
    assert mastery_bubbles(1.0) == 5


def test_coach_streaks_and_fsrs():
    diff, cs, ws = 2, 2, 0
    diff, cs, ws = update_streaks_and_difficulty(diff, cs, ws, True)
    assert diff == 3 and cs == 0

    diff, cs, ws = update_streaks_and_difficulty(diff, cs, ws, False)
    diff, cs, ws = update_streaks_and_difficulty(diff, cs, ws, False)
    assert diff == 2 and ws == 0

    due, state = schedule_next_review({}, 0.95)
    assert due is not None
    assert isinstance(state, dict)


def test_planner_clamps_minutes():
    days = [StudyPlanDay(day=1, skill="Event Loop", activity="quiz", minutes=60)]
    clamped = clamp_daily_minutes(days, 25)
    assert clamped[0].minutes == 25


def test_ssrf_blocks_localhost_and_private_ips():
    with pytest.raises(SSRFBlockedError):
        validate_public_url("http://127.0.0.1:8000/secret")
    with pytest.raises(SSRFBlockedError):
        validate_public_url("file:///etc/passwd")
    with pytest.raises(SSRFBlockedError):
        validate_public_url("http://192.168.1.1/admin")


async def test_verifier_never_sees_answer_key_and_rejects_mismatch():
    candidates = [
        GeneratedQuestion(
            type="mcq",
            stem="What is 2 + 2?",
            options=["3", "4", "5", "6"],
            correct_index=1,
            explanation="2 + 2 = 4",
            difficulty=1,
            source_ids=[1],
        ),
        GeneratedQuestion(
            type="mcq",
            stem="Ambiguous question?",
            options=["A", "B", "C", "D"],
            correct_index=0,
            explanation="...",
            difficulty=2,
            source_ids=[1],
        ),
    ]

    captured_messages = []

    async def fake_complete(task, messages, schema):
        captured_messages.extend(messages)
        return VerifierOutput(
            results=[
                VerifierResultItem(question_no=1, answer_index=1, ambiguous=False, reason="Clear"),
                VerifierResultItem(question_no=2, answer_index=0, ambiguous=True, reason="Two options fit"),
            ]
        )

    with patch("app.agents.verifier.complete", new=AsyncMock(side_effect=fake_complete)):
        results = await verify_questions(candidates)

    user_payload = json.dumps(captured_messages)
    assert "correct_index" not in user_payload
    assert "2 + 2 = 4" not in user_payload
    assert results[0][1] is True
    assert results[1][1] is False
