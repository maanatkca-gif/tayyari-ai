"""Verifier agent: independently solves questions WITHOUT seeing the answer key."""

import json

from app.llm.prompts import VERIFIER_PROMPT, with_schema
from app.llm.router import complete
from app.schemas.agents import GeneratedQuestion, VerifierOutput


async def verify_questions(candidates: list[GeneratedQuestion]) -> list[tuple[GeneratedQuestion, bool, str]]:
    """Verify candidate questions without sending correct_index or explanation.

    Returns a list of (question, accepted, reason) tuples.
    """
    if not candidates:
        return []

    # Strip answer key and explanation completely!
    blind_payload = [
        {
            "question_no": idx + 1,
            "type": q.type,
            "stem": q.stem,
            "options": q.options,
        }
        for idx, q in enumerate(candidates)
    ]
    messages = [
        {"role": "system", "content": with_schema(VERIFIER_PROMPT, VerifierOutput)},
        {"role": "user", "content": json.dumps({"questions": blind_payload})},
    ]
    verdict = await complete("quiz_verify", messages, VerifierOutput)
    by_no = {r.question_no: r for r in verdict.results}

    results: list[tuple[GeneratedQuestion, bool, str]] = []
    for idx, q in enumerate(candidates):
        v = by_no.get(idx + 1)
        if v is None:
            results.append((q, False, "Missing verifier output"))
            continue
        accepted = (not v.ambiguous) and (v.answer_index == q.correct_index)
        results.append((q, accepted, v.reason))
    return results
