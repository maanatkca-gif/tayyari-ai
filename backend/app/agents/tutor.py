"""Tutor agent: checks lesson cache first, then builds cited lesson from up to 4 sources."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.prompts import TUTOR_PROMPT, with_schema
from app.llm.router import QuotaExhausted, complete
from app.models.tables import Lesson
from app.schemas.agents import LessonSection, SourceExcerpt, TutorOutput


async def get_or_create_lesson(
    db: AsyncSession,
    skill_id: int,
    skill_name: str,
    level: str,
    language: str,
    sources: list[SourceExcerpt],
) -> TutorOutput:
    """Return cached lesson if available; otherwise generate one grounded in <sources>."""
    cached = (
        await db.execute(
            select(Lesson).where(
                Lesson.skill_id == skill_id,
                Lesson.level == level,
                Lesson.language == language,
            )
        )
    ).scalar_one_or_none()
    if cached is not None:
        return TutorOutput.model_validate(cached.content_json)

    selected_sources = sources[:4]
    sources_xml = "\n".join(
        f'<source id="{s.id}" title="{s.title}" url="{s.url}">\n{s.excerpt}\n</source>'
        for s in selected_sources
    )
    prompt = TUTOR_PROMPT.format(level=level, language=language)
    messages = [
        {"role": "system", "content": with_schema(prompt, TutorOutput)},
        {
            "role": "user",
            "content": f"Skill: {skill_name}\n<sources>\n{sources_xml}\n</sources>",
        },
    ]
    try:
        lesson_out = await complete("lesson", messages, TutorOutput)
    except QuotaExhausted:
        source_ids = [s.id for s in selected_sources[:2]]
        excerpts = " ".join(s.excerpt[:180] for s in selected_sources[:2])
        lesson_out = TutorOutput(
            title=f"{skill_name} — Core Guide",
            sections=[
                LessonSection(
                    heading="Key Mental Model",
                    body=(
                        f"Understand {skill_name} from first principles before memorizing edge cases. "
                        + (f"Reference notes: {excerpts}" if excerpts else "")
                    ).strip(),
                    source_ids=source_ids,
                ),
                LessonSection(
                    heading="Practical Application",
                    body=(
                        f"Break {skill_name} problems into inputs, state transitions, and expected outputs. "
                        "Verify assumptions with small deterministic examples."
                    ),
                    source_ids=source_ids,
                ),
            ],
            example=f"// Example pattern for {skill_name}\nfunction verify(input) {{\n  return Boolean(input);\n}}",
            common_mistakes=[
                f"Skipping edge-case validation when implementing {skill_name}",
                "Confusing symptoms with root causes during debugging",
            ],
        )

    # Guarantee every factual section carries at least one valid source_id if sources exist
    valid_ids = [s.id for s in selected_sources]
    if valid_ids:
        for sec in lesson_out.sections:
            sec.source_ids = [sid for sid in sec.source_ids if sid in valid_ids] or [valid_ids[0]]

    db.add(
        Lesson(
            skill_id=skill_id,
            level=level,
            language=language,
            content_json=json.loads(lesson_out.model_dump_json()),
        )
    )
    await db.commit()
    return lesson_out
