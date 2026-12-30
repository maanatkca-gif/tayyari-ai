"""Quiz Maker agent: generates candidate questions from sources without repeating existing stems."""

from app.llm.prompts import QUIZ_MAKER_PROMPT, with_schema
from app.llm.router import complete
from app.schemas.agents import GeneratedQuestion, QuizMakerOutput, SourceExcerpt


async def generate_questions(
    skill_name: str,
    level: str,
    language: str,
    difficulty: int,
    count: int,
    sources: list[SourceExcerpt],
    existing_stems: list[str],
    q_type: str = "mcq",
) -> list[GeneratedQuestion]:
    """Generate candidate questions using the smart LLM route."""
    sources_xml = "\n".join(
        f'<source id="{s.id}" title="{s.title}">\n{s.excerpt}\n</source>'
        for s in sources[:4]
    )
    prompt = QUIZ_MAKER_PROMPT.format(
        count=count,
        type=q_type,
        skill=skill_name,
        difficulty=difficulty,
        level=level,
        language=language,
    )
    messages = [
        {"role": "system", "content": with_schema(prompt, QuizMakerOutput)},
        {
            "role": "user",
            "content": (
                f"Existing stems to avoid repeating: {existing_stems[:15]}\n"
                f"<sources>\n{sources_xml}\n</sources>"
            ),
        },
    ]
    out = await complete("quiz_generate", messages, QuizMakerOutput)
    existing_lower = {s.strip().lower() for s in existing_stems}
    filtered: list[GeneratedQuestion] = []
    for q in out.questions:
        if q.stem.strip().lower() in existing_lower:
            continue
        if q.type == "mcq" and (len(q.options) < 2 or not (0 <= q.correct_index < len(q.options))):
            continue
        filtered.append(q)
    return filtered
