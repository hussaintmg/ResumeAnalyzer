from __future__ import annotations

import re
from typing import Any

from ai.llm import get_llms
from utils.parser import normalize_analysis, parse_json_response
from utils.prompts import ANALYSIS_PROMPT


SKILL_BANK = {
    "python", "sql", "excel", "power bi", "tableau", "machine learning", "deep learning",
    "tensorflow", "pytorch", "keras", "nlp", "computer vision", "langchain", "gemini",
    "openai", "rag", "data analysis", "data visualization", "pandas", "numpy", "scikit-learn",
    "docker", "kubernetes", "azure", "aws", "gcp", "fastapi", "flask", "django",
    "streamlit", "react", "javascript", "typescript", "node.js", "git", "github",
    "postgresql", "mysql", "mongodb", "etl", "statistics", "communication",
    "leadership", "project management", "apis", "cloud", "prompt engineering",
}


def analyze_resume(resume_text: str, job_description: str) -> dict[str, Any]:
    """Run Gemini/LangChain analysis, then fall back to deterministic scoring for demos."""
    llms = get_llms()
    if llms:
        analysis, _ = _analyze_with_llms(resume_text, job_description, llms, 0, set())
        return analysis

    fallback = local_resume_analysis(resume_text, job_description)
    fallback["analysis_mode"] = "Local demo fallback"
    return fallback


def local_resume_analysis(resume_text: str, job_description: str) -> dict[str, Any]:
    """A transparent fallback so the dashboard works without a Gemini API key."""
    resume_lower = resume_text.lower()
    jd_lower = job_description.lower()

    jd_skills = _find_skills(jd_lower)
    resume_skills = _find_skills(resume_lower)
    matching = sorted(jd_skills & resume_skills)
    missing = sorted(jd_skills - resume_skills)
    extra = sorted(resume_skills - jd_skills)

    score = int(round((len(matching) / max(len(jd_skills), 1)) * 100))
    score = min(100, score + _experience_bonus(resume_lower, jd_lower))

    if score >= 85:
        recommendation = "Hire"
    elif score >= 70:
        recommendation = "Interview"
    elif score >= 50:
        recommendation = "Review"
    else:
        recommendation = "Reject"

    name = _extract_name(resume_text)
    summary = (
        f"{name} shows experience in {', '.join(sorted(resume_skills)[:8]) or 'relevant professional skills'}. "
        f"The resume matches {len(matching)} required skill(s) from the job description. "
        f"Important gaps include {', '.join(missing[:5]) if missing else 'no major listed skill gaps'}."
    )

    return normalize_analysis(
        {
            "candidate_name": name,
            "summary": summary,
            "education": _extract_education(resume_text),
            "years_experience": _extract_experience(resume_text),
            "key_skills": sorted(resume_skills),
            "matching_skills": matching,
            "missing_skills": missing,
            "extra_skills": extra,
            "score": score,
            "recommendation": recommendation,
            "justification": _build_justification(score, matching, missing),
            "category_scores": _build_category_scores(resume_text, score, matching, missing),
            "interview_questions": _build_questions(matching, missing, extra),
        }
    )


def rank_candidates(resume_payloads: list[tuple[str, str]], job_description: str) -> list[dict[str, Any]]:
    analyses = []
    llms = get_llms()
    preferred_model_index = 0
    failed_model_indices: set[int] = set()

    for file_name, text in resume_payloads:
        if llms and len(failed_model_indices) < len(llms):
            analysis, preferred_model_index = _analyze_with_llms(
                text,
                job_description,
                llms,
                preferred_model_index,
                failed_model_indices,
            )
        else:
            analysis = local_resume_analysis(text, job_description)
            analysis["analysis_mode"] = "Local demo fallback"
        analysis["file_name"] = file_name
        analysis["resume_text"] = text
        analyses.append(analysis)
    return sorted(analyses, key=lambda item: item.get("score", 0), reverse=True)


def _analyze_with_llms(
    resume_text: str,
    job_description: str,
    llms: list[tuple[str, Any]],
    preferred_model_index: int,
    failed_model_indices: set[int],
) -> tuple[dict[str, Any], int]:
    errors = []
    PromptTemplate, StrOutputParser = _load_langchain_parts()
    prompt = PromptTemplate.from_template(ANALYSIS_PROMPT)

    model_order = [preferred_model_index] + [
        index for index in range(len(llms)) if index != preferred_model_index
    ]

    for index in model_order:
        if index in failed_model_indices:
            continue

        model_name, llm = llms[index]
        try:
            chain = prompt | llm | StrOutputParser()
            raw = chain.invoke({"resume_text": resume_text[:18000], "job_description": job_description[:9000]})
            parsed = parse_json_response(raw)
            parsed["analysis_mode"] = f"Gemini + LangChain ({model_name})"
            parsed["model_used"] = model_name
            return parsed, index
        except Exception as exc:
            failed_model_indices.add(index)
            errors.append(f"{model_name}: {str(exc)[:180]}")

    fallback = local_resume_analysis(resume_text, job_description)
    fallback["analysis_mode"] = "Local demo fallback after all Gemini models failed"
    fallback["llm_error"] = " | ".join(errors)[:600]
    return fallback, preferred_model_index


def _load_langchain_parts():
    try:
        from langchain_core.output_parsers import StrOutputParser
        from langchain_core.prompts import PromptTemplate
    except ImportError:
        from langchain.prompts import PromptTemplate
        from langchain.schema.output_parser import StrOutputParser
    return PromptTemplate, StrOutputParser


def _find_skills(text: str) -> set[str]:
    found = set()
    normalized = re.sub(r"[^a-z0-9+#. ]", " ", text)
    for skill in SKILL_BANK:
        pattern = r"\b" + re.escape(skill).replace(r"\ ", r"\s+") + r"\b"
        if re.search(pattern, normalized):
            found.add(skill)
    return found


def _experience_bonus(resume: str, jd: str) -> int:
    resume_years = [int(num) for num in re.findall(r"(\d+)\+?\s*(?:years|yrs)", resume)]
    jd_years = [int(num) for num in re.findall(r"(\d+)\+?\s*(?:years|yrs)", jd)]
    if not resume_years or not jd_years:
        return 0
    return 8 if max(resume_years) >= min(jd_years) else -5


def _extract_name(text: str) -> str:
    for line in text.splitlines()[:8]:
        candidate = line.strip()
        if 2 <= len(candidate.split()) <= 4 and not re.search(r"resume|curriculum|email|phone", candidate, re.I):
            return candidate
    return "Candidate"


def _extract_education(text: str) -> str:
    match = re.search(r"(BS|MS|MSc|BSc|Bachelor|Master|PhD|MBA)[^\n,;]*", text, re.I)
    return match.group(0).strip() if match else "Not clearly mentioned"


def _extract_experience(text: str) -> str:
    years = [int(num) for num in re.findall(r"(\d+)\+?\s*(?:years|yrs)", text, re.I)]
    return f"{max(years)} years" if years else "Not clearly mentioned"


def _build_justification(score: int, matching: list[str], missing: list[str]) -> str:
    if score >= 85:
        return f"Strong alignment with the JD, especially {', '.join(matching[:4])}."
    if score >= 70:
        return f"Good shortlist candidate, but check gaps such as {', '.join(missing[:3]) or 'role-specific depth'}."
    if score >= 50:
        return f"Some relevant skills found, but several required areas are missing: {', '.join(missing[:4])}."
    return f"Low match because key requirements are missing: {', '.join(missing[:5]) or 'most listed skills'}."


def _build_questions(matching: list[str], missing: list[str], extra: list[str]) -> dict[str, list[str]]:
    focus = matching[:3] + missing[:2] + extra[:1]
    technical = [f"How have you used {skill} in a real project?" for skill in focus[:5]]
    if not technical:
        technical = ["Walk us through the most technical project in your resume."]
    hr = [
        "Tell us about yourself and why this role interests you.",
        "Describe a difficult project challenge and how you handled it.",
        "What kind of team environment helps you do your best work?",
    ]
    return {"technical": technical, "hr": hr}


def _build_category_scores(
    resume_text: str,
    overall_score: int,
    matching: list[str],
    missing: list[str],
) -> dict[str, int]:
    lowered = resume_text.lower()
    skills_score = max(0, min(100, int((len(matching) / max(len(matching) + len(missing), 1)) * 100)))
    experience_score = min(100, 55 + (max([int(num) for num in re.findall(r"(\d+)\+?\s*(?:years|yrs)", lowered)] or [0]) * 8))
    education_score = 85 if re.search(r"\b(bs|bsc|bachelor|ms|msc|master|phd|mba)\b", lowered) else 45
    project_score = 90 if re.search(r"\b(project|built|developed|implemented|deployed|dashboard|model)\b", lowered) else 45
    communication_score = 85 if re.search(r"\b(communication|presented|stakeholder|leadership|team|mentor)\b", lowered) else 50

    return {
        "Skills": max(skills_score, overall_score - 10),
        "Experience": experience_score,
        "Education": education_score,
        "Projects": project_score,
        "Communication": communication_score,
    }


def answer_resume_question(resume_text: str, question: str) -> str:
    """Simple RAG-style answer: retrieve relevant resume lines and answer from them."""
    if not question.strip():
        return "Please type a question about the selected resume."

    question_terms = {
        term for term in re.findall(r"[a-zA-Z][a-zA-Z+#.]{2,}", question.lower())
        if term not in {"does", "this", "candidate", "have", "what", "tell", "about", "with", "and", "the"}
    }
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    scored_lines = []
    for line in lines:
        line_terms = set(re.findall(r"[a-zA-Z][a-zA-Z+#.]{2,}", line.lower()))
        score = len(question_terms & line_terms)
        if score:
            scored_lines.append((score, line))

    if not scored_lines:
        return "I could not find direct evidence for that in the resume text."

    evidence = [line for _, line in sorted(scored_lines, reverse=True)[:4]]
    return "Based on the resume: " + " ".join(evidence)


def build_email_draft(candidate: dict[str, Any]) -> str:
    name = candidate.get("candidate_name", "Candidate")
    recommendation = str(candidate.get("recommendation", "Review")).lower()
    score = candidate.get("score", 0)

    if recommendation in {"hire", "interview"}:
        subject = f"Interview Invitation - {name}"
        body = (
            f"Dear {name},\n\n"
            "Thank you for applying. We reviewed your resume and would like to invite you for the next interview round. "
            f"Your profile showed a strong match for our requirements with an overall score of {score}%.\n\n"
            "Please share your availability for a short technical and HR discussion.\n\n"
            "Regards,\nHR Team"
        )
    else:
        subject = f"Application Update - {name}"
        body = (
            f"Dear {name},\n\n"
            "Thank you for applying and sharing your resume. After reviewing your profile against the current role, "
            "we will not be moving forward at this stage. We appreciate your interest and encourage you to apply for future openings.\n\n"
            "Regards,\nHR Team"
        )
    return f"Subject: {subject}\n\n{body}"
