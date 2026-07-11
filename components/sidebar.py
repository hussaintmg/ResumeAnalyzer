from __future__ import annotations

import streamlit as st


def render_sidebar():
    with st.sidebar:
        st.image("https://img.icons8.com/color/96/artificial-intelligence.png", width=64)
        st.title("HR Assistant")
        st.caption("AI resume screening dashboard")

        st.markdown("### Inputs")
        jd_file = st.file_uploader("Upload Job Description PDF", type=["pdf"], key="jd_file")
        jd_text = st.text_area("Or paste Job Description", height=180, placeholder="Paste role requirements here...")
        resumes = st.file_uploader(
            "Upload Resume PDF(s)",
            type=["pdf"],
            accept_multiple_files=True,
            key="resume_files",
        )

        st.markdown("### Settings")
        show_extracted = st.toggle("Show extracted PDF text", value=False)
        st.caption("Gemini runs when GOOGLE_API_KEY is configured. Otherwise demo fallback is used.")

    return jd_file, jd_text, resumes, show_extracted
