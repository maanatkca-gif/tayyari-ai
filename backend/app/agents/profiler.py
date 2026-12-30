"""Profiler agent: builds 5-10 ordered skills for a learner's topic and goal."""

from app.llm.prompts import PROFILER_PROMPT, with_schema
from app.llm.router import QuotaExhausted, complete
from app.schemas.agents import ProfilerOutput, ProfileSkillOut


async def run_profiler(role: str, level: str, goal: str, topic: str, language: str) -> ProfilerOutput:
    """Generate ordered skill list via LLM, falling back to a clean default curriculum on quota exhaustion."""
    messages = [
        {"role": "system", "content": with_schema(PROFILER_PROMPT, ProfilerOutput)},
        {
            "role": "user",
            "content": f"Role: {role}\nLevel: {level}\nGoal: {goal}\nTopic: {topic}\nLanguage: {language}",
        },
    ]
    try:
        return await complete("profile", messages, ProfilerOutput)
    except QuotaExhausted:
        return ProfilerOutput(
            skills=[
                ProfileSkillOut(name=f"{topic}: Core Fundamentals", weight=1.5, prerequisite_names=[]),
                ProfileSkillOut(name=f"{topic}: Data Flow & State", weight=1.3, prerequisite_names=[f"{topic}: Core Fundamentals"]),
                ProfileSkillOut(name=f"{topic}: Async & Concurrency", weight=1.4, prerequisite_names=[f"{topic}: Data Flow & State"]),
                ProfileSkillOut(name=f"{topic}: Security & Performance", weight=1.2, prerequisite_names=[f"{topic}: Async & Concurrency"]),
                ProfileSkillOut(name=f"{topic}: Testing & Architecture", weight=1.1, prerequisite_names=[f"{topic}: Security & Performance"]),
            ]
        )
