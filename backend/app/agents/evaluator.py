"""Evaluator agent: grades MCQ in code and written answers via LLM against rubric."""

from app.llm.prompts import EVALUATOR_PROMPT, with_schema
from app.llm.router import QuotaExhausted, complete
from app.schemas.agents import EvaluatorOutput


async def evaluate_answer(
    question_type: str,
    student_answer: str,
    correct_index: int,
    options: list[str],
    rubric: str | None,
    explanation: str,
) -> EvaluatorOutput:
    """Grade MCQ deterministically in code; grade written answers via LLM."""
    if question_type == "mcq":
        try:
            selected = int(student_answer)
        except ValueError:
            selected = -1
        is_right = selected == correct_index
        chosen_label = options[selected] if 0 <= selected < len(options) else "Invalid choice"
        right_label = options[correct_index] if 0 <= correct_index < len(options) else ""
        return EvaluatorOutput(
            score=1.0 if is_right else 0.0,
            strengths=[f"Selected: {chosen_label}"] if is_right else [],
            missing=[] if is_right else [f"Expected: {right_label}"],
            feedback=explanation,
        )

    messages = [
        {"role": "system", "content": with_schema(EVALUATOR_PROMPT, EvaluatorOutput)},
        {
            "role": "user",
            "content": (
                f"Rubric: {rubric or explanation}\n"
                f"<student_answer>\n{student_answer[:2000]}\n</student_answer>"
            ),
        },
    ]
    try:
        return await complete("grade", messages, EvaluatorOutput)
    except QuotaExhausted:
        # Simple keyword overlap fallback when quota is exhausted
        ref_words = {w.lower() for w in (rubric or explanation).split() if len(w) > 4}
        ans_words = {w.lower() for w in student_answer.split() if len(w) > 4}
        overlap = len(ref_words & ans_words) / max(1, len(ref_words))
        score = round(min(1.0, overlap * 1.5), 2)
        return EvaluatorOutput(
            score=score,
            strengths=["Attempted written explanation"],
            missing=[] if score >= 0.6 else ["Cover key concepts from the rubric"],
            feedback=explanation,
        )
