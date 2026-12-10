"""Stable question-id helpers for analysis (no invented {prefix}_{n} keys)."""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence


def missing_selected_question_ids(
    questions: Mapping[str, Any],
    selected_question_ids: Sequence[str],
) -> List[str]:
    return [qid for qid in selected_question_ids if qid not in questions]


def missing_question_ids_error(
    missing: Sequence[str],
    questions: Mapping[str, Any],
) -> Dict[str, str]:
    sample = list(questions)[:12]
    return {
        "error": (f"Selected question id(s) not in loaded set: {list(missing)} " f"(loaded {len(questions)}; sample={sample})")
    }


def resolve_framework_question_set(
    analyzer_question_set: Optional[str],
    *,
    last_question_set: Optional[str] = None,
    current_question_set: Optional[str] = None,
    session_question_set: Optional[str] = None,
) -> Optional[str]:
    """Framework / set id for cache — never parse descriptive QIDs with split('_')."""
    return analyzer_question_set or last_question_set or current_question_set or session_question_set or None


def map_process_document_result(
    result: Mapping[str, Any],
    questions: Mapping[str, Any],
) -> Dict[str, Any]:
    """Normalize analyzer yields for the UI (keep QID; optional display number)."""
    if "status" in result or "error" in result:
        return dict(result)

    question_id = result.get("question_id")
    if not question_id:
        return dict(result)

    qmeta = questions.get(question_id) if isinstance(questions.get(question_id), dict) else {}
    new_result: Dict[str, Any] = {
        "question_id": question_id,
        "question_number": result.get("question_number") or qmeta.get("number"),
    }
    if "result" in result and isinstance(result["result"], dict):
        new_result.update(result["result"])
    else:
        for key, value in result.items():
            if key not in ("question_id", "question_number"):
                new_result[key] = value
    return new_result
