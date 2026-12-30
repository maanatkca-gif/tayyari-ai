"""Planner agent: creates a study plan prioritizing weak/high-weight skills within daily minutes."""

import json
from typing import Any

from app.llm.prompts import PLANNER_PROMPT, with_schema
from app.llm.router import QuotaExhausted, complete
from app.schemas.agents import PlannerOutput, StudyPlanDay


def clamp_daily_minutes(days: list[StudyPlanDay], minutes_per_day: int) -> list[StudyPlanDay]:
    """Ensure every scheduled day fits within the learner's daily minutes budget."""
    clamped: list[StudyPlanDay] = []
    for item in days:
        clamped.append(
            StudyPlanDay(
                day=item.day,
                skill=item.skill,
                activity=item.activity,
                minutes=min(item.minutes, minutes_per_day),
            )
        )
    return clamped


async def run_planner(
    skills_with_mastery: list[dict[str, Any]],
    minutes_per_day: int,
    deadline: str | None,
) -> PlannerOutput:
    """Generate a 7-day study plan prioritizing weak and high-weight skills."""
    sorted_skills = sorted(
        skills_with_mastery,
        key=lambda s: (s.get("mastery", 0.0), -s.get("weight", 1.0)),
    )
    messages = [
        {"role": "system", "content": with_schema(PLANNER_PROMPT, PlannerOutput)},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "skills": sorted_skills,
                    "minutes_per_day": minutes_per_day,
                    "deadline": deadline or "14 days",
                }
            ),
        },
    ]
    try:
        out = await complete("plan", messages, PlannerOutput)
        return PlannerOutput(days=clamp_daily_minutes(out.days, minutes_per_day))
    except QuotaExhausted:
        days: list[StudyPlanDay] = []
        if not sorted_skills:
            return PlannerOutput(days=[])
        activities = ["lesson", "quiz", "review", "quiz", "lesson", "review", "mock"]
        for idx in range(7):
            skill = sorted_skills[idx % len(sorted_skills)]
            act = activities[idx % len(activities)]
            days.append(
                StudyPlanDay(
                    day=idx + 1,
                    skill=str(skill["name"]),
                    activity=act,  # type: ignore[arg-type]
                    minutes=minutes_per_day,
                )
            )
        return PlannerOutput(days=days)
