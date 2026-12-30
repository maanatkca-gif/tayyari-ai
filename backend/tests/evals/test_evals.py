"""30-item hand-checked evaluation harness for Evaluator & Verifier contracts."""

import json
from pathlib import Path

from app.agents.evaluator import evaluate_answer


async def test_30_hand_checked_eval_items():
    items_path = Path(__file__).parent / "eval_items.json"
    items = json.loads(items_path.read_text(encoding="utf-8"))
    assert len(items) == 30

    for item in items:
        assert len(item["options"]) == 4
        assert 0 <= item["correct_index"] < 4
        res = await evaluate_answer(
            question_type="mcq",
            student_answer=str(item["correct_index"]),
            correct_index=item["correct_index"],
            options=item["options"],
            rubric=None,
            explanation="Verified eval item",
        )
        assert res.score == 1.0, f"Eval item {item['id']} failed"
