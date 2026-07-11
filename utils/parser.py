from __future__ import annotations

import json
import re
from typing import Any


DEFAULT_ANALYSIS: dict[str, Any] = {
    "candidate_name": "Unknown Candidate",
    "summary": "No summary available.",
    "education": "Not found",
    "years_experience": "Not found",
    "key_skills": [],
    "matching_skills": [],
    "missing_skills": [],
    "extra_skills": [],
    "score": 0,
    "recommendation": "Review",
    "justification": "The AI response could not be parsed completely.",
    "interview_questions": {"technical": [], "hr": []},
    "category_scores": {
        "Skills": 0,
        "Experience": 0,
        "Education": 0,
        "Projects": 0,
        "Communication": 0,
    },
}


def parse_json_response(raw_text: str) -> dict[str, Any]:
    """Parse strict JSON, or recover JSON from a Markdown/code-fenced LLM answer."""
    if not raw_text:
        return DEFAULT_ANALYSIS.copy()

    candidates = [
        raw_text.strip(),
        _extract_code_fence(raw_text),
        _extract_json_object(raw_text),
    ]

    for candidate in candidates:
        if not candidate:
            continue
        try:
            data = json.loads(candidate)
            return normalize_analysis(data)
        except json.JSONDecodeError:
            continue

    fallback = DEFAULT_ANALYSIS.copy()
    fallback["summary"] = raw_text.strip()[:700]
    return fallback


def normalize_analysis(data: dict[str, Any]) -> dict[str, Any]:
    normalized = DEFAULT_ANALYSIS.copy()
    normalized.update({k: v for k, v in data.items() if v is not None})

    for key in ["key_skills", "matching_skills", "missing_skills", "extra_skills"]:
        normalized[key] = _as_list(normalized.get(key))

    questions = normalized.get("interview_questions")
    if isinstance(questions, list):
        questions = {"technical": questions, "hr": []}
    if not isinstance(questions, dict):
        questions = {"technical": [], "hr": []}
    normalized["interview_questions"] = {
        "technical": _as_list(questions.get("technical")),
        "hr": _as_list(questions.get("hr")),
    }

    try:
        normalized["score"] = max(0, min(100, int(float(normalized.get("score", 0)))))
    except (TypeError, ValueError):
        normalized["score"] = 0

    normalized["category_scores"] = _normalize_category_scores(normalized.get("category_scores"), normalized["score"])
    return normalized


def _extract_code_fence(text: str) -> str:
    match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else ""


def _extract_json_object(text: str) -> str:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return ""
    return text[start : end + 1]


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        parts = re.split(r",|\n|;", value)
        return [part.strip(" -•") for part in parts if part.strip(" -•")]
    return [str(value)]


def _normalize_category_scores(value: Any, fallback_score: int) -> dict[str, int]:
    defaults = {
        "Skills": fallback_score,
        "Experience": max(0, fallback_score - 8),
        "Education": max(0, fallback_score - 12),
        "Projects": max(0, fallback_score - 10),
        "Communication": max(0, fallback_score - 15),
    }
    if not isinstance(value, dict):
        return defaults

    scores = defaults.copy()
    for key in scores:
        raw = value.get(key) or value.get(key.lower())
        try:
            scores[key] = max(0, min(100, int(float(raw))))
        except (TypeError, ValueError):
            pass
    return scores
