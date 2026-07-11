from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from ai.chains import answer_resume_question, build_email_draft, rank_candidates
from components.ranking import render_metrics, render_radar_chart, render_ranking
from components.sidebar import render_sidebar
from components.uploader import collect_job_description, collect_resumes
from utils.auth import require_login
from utils.database import save_analysis_history


st.set_page_config(
    page_title="AI Recruitment Assistant",
    page_icon="HR",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background: #0f172a;
        color: #e5e7eb;
    }
    [data-testid="stSidebar"] {
        background: #111827;
        border-right: 1px solid #334155;
    }
    h1, h2, h3, h4, h5, h6,
    p, li, label, span, div {
        color: #e5e7eb;
        letter-spacing: 0;
    }
    .stMarkdown, .stCaption, [data-testid="stCaptionContainer"] {
        color: #cbd5e1;
    }
    [data-testid="stTextArea"] textarea,
    [data-testid="stTextInput"] input,
    [data-testid="stFileUploader"] section {
        background: #1e293b;
        color: #f8fafc;
        border-color: #475569;
    }
    [data-testid="stTextArea"] textarea::placeholder,
    [data-testid="stTextInput"] input::placeholder {
        color: #94a3b8;
    }
    div[data-testid="stMetric"] {
        background: #111827;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.18);
    }
    div[data-testid="stMetric"] [data-testid="stMetricLabel"],
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #f8fafc;
    }
    .candidate-card {
        background: #111827;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 18px;
        margin-bottom: 14px;
    }
    [data-testid="stExpander"] {
        background: #111827;
        border: 1px solid #334155;
        border-radius: 8px;
    }
    [data-testid="stExpander"] summary {
        color: #f8fafc;
    }
    [data-testid="stDataFrame"] {
        background: #111827;
        border: 1px solid #334155;
        border-radius: 8px;
    }
    .stAlert {
        background: #1e293b;
        color: #e5e7eb;
        border: 1px solid #475569;
    }
    .pill {
        display: inline-block;
        padding: 4px 9px;
        border-radius: 999px;
        background: #1d4ed8;
        color: #eff6ff;
        margin: 3px 4px 3px 0;
        font-size: 12px;
    }
    .small-muted { color: #94a3b8; font-size: 13px; }
    button[kind="primary"] {
        background: #2563eb;
        border-color: #2563eb;
        color: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <style>
    /* Keep colored skill chips readable on the new dark background. */
    .pill[style*="#fff7ed"] {
        background: #7c2d12 !important;
        color: #ffedd5 !important;
    }
    .pill[style*="#ecfeff"] {
        background: #155e75 !important;
        color: #cffafe !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def main() -> None:
    if not require_login():
        return

    jd_file, jd_text, resumes, show_extracted = render_sidebar()

    st.title("AI Recruitment Assistant Dashboard")
    st.caption("Upload a job description and one or more resumes to generate candidate summaries, match scores, HR feedback, and interview questions.")

    cta_col, info_col = st.columns([1, 2])
    analyze_clicked = cta_col.button("Analyze Resumes", type="primary", use_container_width=True)

    if not analyze_clicked and "analysis_results" not in st.session_state:
        render_empty_state()
        return

    if analyze_clicked:
        job_description = collect_job_description(jd_file, jd_text)
        resume_payloads = collect_resumes(resumes)

        if not job_description:
            st.error("Please upload or paste a job description first.")
            return
        if not resume_payloads:
            st.error("Please upload at least one resume PDF.")
            return

        if show_extracted:
            with st.expander("Extracted Job Description Text"):
                st.text(job_description[:8000])
            with st.expander("Extracted Resume Text"):
                for file_name, text in resume_payloads:
                    st.markdown(f"**{file_name}**")
                    st.text(text[:5000])

        with st.spinner("Analyzing resumes and building ranking..."):
            results = rank_candidates(resume_payloads, job_description)
        st.session_state["analysis_results"] = results
        st.session_state["analysis_timestamp"] = datetime.now().strftime("%Y%m%d_%H%M%S")

        output_frame = None
        st.success("Analysis complete.")
    else:
        results = st.session_state["analysis_results"]
        output_frame = None

    llm_errors = [item.get("llm_error") for item in results if item.get("llm_error")]
    if llm_errors:
        st.warning(
            "Gemini model call failed for one or more resumes, so the app used local fallback scoring. "
            "Check `GEMINI_MODEL` in `.env` or use a model available for your API key."
        )
    render_metrics(results)
    tabs = st.tabs(["Ranking", "Radar", "Candidate Cards", "Chat with Resume", "Email Drafts"])

    with tabs[0]:
        ranking_frame = render_ranking(results)
        output_frame = ranking_frame
        csv = ranking_frame.to_csv(index=False).encode("utf-8")
        st.download_button("Download Ranking CSV", csv, "candidate_ranking.csv", "text/csv")

    with tabs[1]:
        render_radar_chart(results)

    with tabs[2]:
        render_candidate_cards(results)

    with tabs[3]:
        render_resume_chat(results)

    with tabs[4]:
        render_email_drafts(results)

    if analyze_clicked and output_frame is not None:
        save_outputs(results, output_frame)
        saved, message = save_analysis_history(results)
        st.caption(message if saved else f"MongoDB: {message}")


def render_empty_state() -> None:
    left, right = st.columns([1.1, 0.9])
    with left:
        st.subheader("What this dashboard produces")
        st.write(
            "Candidate summary, skill matching, missing skills, overall score, HR recommendation, justification, interview questions, ranking table, and CSV export."
        )
        st.markdown(
            """
            - Upload 1 job description PDF or paste JD text.
            - Upload single or multiple resume PDFs.
            - Click **Analyze Resumes** to rank candidates.
            """
        )
    with right:
        st.subheader("Recommended workflow")
        st.write("Start with the sample PDFs in `data/sample_job_descriptions` and `data/sample_resumes`, then replace them with your own files for the final demo.")


def render_candidate_cards(results: list[dict]) -> None:
    st.subheader("Detailed Candidate Analysis")
    for item in results:
        with st.expander(f"{item.get('candidate_name', 'Candidate')} - {item.get('score', 0)}% - {item.get('recommendation', 'Review')}", expanded=False):
            st.markdown(f"**Summary:** {item.get('summary', '')}")
            render_voice_summary_button(item)
            st.markdown(f"**Education:** {item.get('education', 'Not found')}")
            st.markdown(f"**Experience:** {item.get('years_experience', 'Not found')}")
            st.markdown(f"**Justification:** {item.get('justification', '')}")

            cols = st.columns(3)
            cols[0].markdown("**Matching Skills**")
            cols[0].markdown(_pills(item.get("matching_skills", [])), unsafe_allow_html=True)
            cols[1].markdown("**Missing Skills**")
            cols[1].markdown(_pills(item.get("missing_skills", []), "#fff7ed", "#9a3412"), unsafe_allow_html=True)
            cols[2].markdown("**Extra Skills**")
            cols[2].markdown(_pills(item.get("extra_skills", []), "#ecfeff", "#155e75"), unsafe_allow_html=True)

            questions = item.get("interview_questions", {})
            q1, q2 = st.columns(2)
            q1.markdown("**Technical Questions**")
            for question in questions.get("technical", []):
                q1.write(f"- {question}")
            q2.markdown("**HR Questions**")
            for question in questions.get("hr", []):
                q2.write(f"- {question}")
            st.caption(f"Source: {item.get('file_name', '')} - Mode: {item.get('analysis_mode', '')}")


def render_resume_chat(results: list[dict]) -> None:
    st.subheader("Chat with Resume")
    selected_name = st.selectbox(
        "Select candidate",
        [item.get("candidate_name", "Candidate") for item in results],
        key="chat_candidate",
    )
    selected = next(item for item in results if item.get("candidate_name", "Candidate") == selected_name)
    question = st.text_input("Ask a question", placeholder="Does this candidate have leadership experience?")
    if st.button("Ask Resume", type="primary"):
        st.write(answer_resume_question(selected.get("resume_text", ""), question))


def render_email_drafts(results: list[dict]) -> None:
    st.subheader("Email Draft Generator")
    for item in results:
        with st.expander(f"{item.get('candidate_name', 'Candidate')} - {item.get('recommendation', 'Review')}"):
            st.text_area(
                "Draft",
                value=build_email_draft(item),
                height=220,
                key=f"email_{item.get('file_name', item.get('candidate_name', 'candidate'))}",
            )


def render_voice_summary_button(item: dict) -> None:
    summary = json.dumps(item.get("summary", "No summary available."))
    button_id = f"voice_{abs(hash(item.get('file_name', item.get('candidate_name', 'candidate'))))}"
    components.html(
        f"""
        <button id="{button_id}" style="
            background:#2563eb;color:white;border:0;border-radius:6px;
            padding:8px 12px;margin:6px 0;cursor:pointer;
        ">Play Voice Summary</button>
        <script>
        document.getElementById("{button_id}").onclick = function() {{
            const utterance = new SpeechSynthesisUtterance({summary});
            utterance.rate = 0.95;
            window.speechSynthesis.cancel();
            window.speechSynthesis.speak(utterance);
        }};
        </script>
        """,
        height=48,
    )


def _pills(values: list[str], bg: str = "#eef2ff", color: str = "#3730a3") -> str:
    if not values:
        return "<span class='small-muted'>None found</span>"
    return " ".join(
        f"<span class='pill' style='background:{bg}; color:{color}'>{value}</span>"
        for value in values
    )


def save_outputs(results: list[dict], ranking_frame) -> None:
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ranking_frame.to_csv(output_dir / f"ranking_{timestamp}.csv", index=False)
    (output_dir / f"analysis_{timestamp}.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
