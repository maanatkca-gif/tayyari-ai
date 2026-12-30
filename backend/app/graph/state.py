"""LangGraph StudyState definition per SKILL.md."""

from typing import Any, Literal, TypedDict


class StudyState(TypedDict, total=False):
    user_id: str
    intent: Literal["onboard", "plan", "learn", "quiz", "answer", "ask"]
    profile: dict[str, Any]
    topic_id: str | None
    skill_id: int | None
    skill_name: str | None
    sources: list[dict[str, Any]]
    lesson: dict[str, Any] | None
    questions: list[dict[str, Any]]
    attempts: list[dict[str, Any]]
    next_action: str | None
    errors: list[str]
