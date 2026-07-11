from __future__ import annotations

import streamlit as st

from utils.pdf_reader import read_uploaded_pdf


def collect_job_description(jd_file, jd_text: str) -> str:
    text_parts = []
    if jd_file:
        with st.spinner("Reading job description PDF..."):
            _, extracted = read_uploaded_pdf(jd_file)
            text_parts.append(extracted)
    if jd_text.strip():
        text_parts.append(jd_text.strip())
    return "\n\n".join(text_parts).strip()


def collect_resumes(resumes) -> list[tuple[str, str]]:
    payloads = []
    for resume in resumes or []:
        with st.spinner(f"Reading {resume.name}..."):
            payloads.append(read_uploaded_pdf(resume))
    return payloads
