from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


def render_metrics(results: list[dict]) -> None:
    if not results:
        return
    top = results[0]
    avg = sum(item["score"] for item in results) / len(results)
    hired = sum(1 for item in results if item["recommendation"].lower() == "hire")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Candidates", len(results))
    col2.metric("Top Score", f"{top['score']}%")
    col3.metric("Average Score", f"{avg:.0f}%")
    col4.metric("Hire Ready", hired)


def build_ranking_frame(results: list[dict]) -> pd.DataFrame:
    rows = []
    for rank, item in enumerate(results, start=1):
        rows.append(
            {
                "Rank": rank,
                "Candidate": item.get("candidate_name", "Candidate"),
                "Score": item.get("score", 0),
                "Recommendation": item.get("recommendation", "Review"),
                "Matching Skills": ", ".join(item.get("matching_skills", [])),
                "Missing Skills": ", ".join(item.get("missing_skills", [])),
                "File": item.get("file_name", ""),
            }
        )
    return pd.DataFrame(rows)


def render_ranking(results: list[dict]) -> pd.DataFrame:
    frame = build_ranking_frame(results)
    st.subheader("Candidate Ranking")
    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d%%"),
        },
    )

    if not frame.empty:
        fig = px.bar(
            frame.sort_values("Score"),
            x="Score",
            y="Candidate",
            orientation="h",
            color="Recommendation",
            range_x=[0, 100],
            color_discrete_map={
                "Hire": "#16a34a",
                "Interview": "#2563eb",
                "Review": "#f59e0b",
                "Reject": "#dc2626",
            },
        )
        fig.update_layout(height=max(320, 58 * len(frame)), margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig, use_container_width=True)

    return frame


def render_radar_chart(results: list[dict]) -> None:
    if not results:
        return

    categories = ["Skills", "Experience", "Education", "Projects", "Communication"]
    fig = go.Figure()
    for item in results[:5]:
        scores = item.get("category_scores", {})
        values = [int(scores.get(category, 0)) for category in categories]
        fig.add_trace(
            go.Scatterpolar(
                r=values + [values[0]],
                theta=categories + [categories[0]],
                fill="toself",
                name=item.get("candidate_name", "Candidate"),
            )
        )

    fig.update_layout(
        polar=dict(
            bgcolor="#111827",
            radialaxis=dict(visible=True, range=[0, 100], color="#cbd5e1", gridcolor="#334155"),
            angularaxis=dict(color="#e5e7eb", gridcolor="#334155"),
        ),
        paper_bgcolor="#0f172a",
        plot_bgcolor="#0f172a",
        font=dict(color="#e5e7eb"),
        margin=dict(l=20, r=20, t=30, b=20),
        height=430,
        legend=dict(orientation="h"),
    )
    st.subheader("Radar Chart Comparison")
    st.plotly_chart(fig, use_container_width=True)
