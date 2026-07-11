ANALYSIS_PROMPT = """
You are an expert AI recruitment assistant helping an HR team shortlist candidates.

Compare the resume against the job description and return ONLY valid JSON.
Do not include Markdown, comments, or extra text.

JSON schema:
{{
  "candidate_name": "Candidate full name if available",
  "summary": "4-6 line HR-friendly summary",
  "education": "Highest relevant education",
  "years_experience": "Estimated years of experience",
  "key_skills": ["skill"],
  "matching_skills": ["skill from resume that matches JD"],
  "missing_skills": ["important JD skill not found in resume"],
  "extra_skills": ["useful resume skill not required in JD"],
  "score": 0,
  "recommendation": "Hire | Interview | Review | Reject",
  "justification": "Short reason for the recommendation",
  "category_scores": {{
    "Skills": 0,
    "Experience": 0,
    "Education": 0,
    "Projects": 0,
    "Communication": 0
  }},
  "interview_questions": {{
    "technical": ["question"],
    "hr": ["question"]
  }}
}}

Scoring guidance:
- 85-100: Hire, excellent match.
- 70-84: Interview, good match with small gaps.
- 50-69: Review, partial match.
- 0-49: Reject, weak match.

Job Description:
{job_description}

Resume:
{resume_text}
"""
