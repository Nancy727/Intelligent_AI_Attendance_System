import streamlit as st

from src.components.confidence import badge, confidence_bar
from src.components.stepper import render_stepper
from src.database.db import DatabaseError, create_attendance
from src.ui.styles import show_confidence_scores


def _clear_pending_attendance() -> None:
    for key in (
        "attendance_images",
        "voice_attendance_results",
        "voice_attendance_subject",
        "_last_camera_signature",
        "_processed_upload_ids",
    ):
        st.session_state.pop(key, None)


def _render_confidence(df) -> None:
    if not show_confidence_scores() or df is None or df.empty:
        return
    with st.container(border=True):
        st.markdown("**Match confidence**")
        shown = 0
        if "Face Match %" in df.columns:
            rows = df[df["Face Match %"].astype(str).str.rstrip("%").str.replace("-", "", regex=False) != ""]
            for _, row in rows.head(4).iterrows():
                raw = str(row["Face Match %"]).replace("%", "").strip()
                try:
                    value = float(raw)
                except ValueError:
                    continue
                confidence_bar(f"Face · {row['Name']}", value, detail=f"{value:.0f}% · Face ✓")
                shown += 1
        if "Match Score" in df.columns:
            rows = df[df["Match Score"].astype(str) != "-"]
            for _, row in rows.head(4).iterrows():
                try:
                    value = float(row["Match Score"]) * 100.0
                except (TypeError, ValueError):
                    continue
                confidence_bar(f"Voice · {row['Name']}", value, detail=f"{value:.0f}% · Voice ✓")
                shown += 1
        if not shown:
            st.caption("No match scores for this session.")


def show_attendance_result(df, logs, subject_name=None):
    render_stepper(active=2)
    st.write("Please review attendance before confirming.")
    if subject_name:
        st.caption(f"Subject: {subject_name}")

    if df is not None and not df.empty:
        present = sum(1 for log in logs if log.get("is_present"))
        total = len(logs)
        c1, c2, c3 = st.columns(3)
        c1.metric("Students", total)
        c2.metric("Present", present)
        c3.metric("Absent", total - present)
        st.markdown(
            f"<div style='margin:.25rem 0 .5rem;'>"
            f"{badge(f'Present ✓  {present}')} {badge(f'Absent ✗  {total - present}', ok=False)}"
            "</div>",
            unsafe_allow_html=True,
        )
        st.dataframe(df, hide_index=True, width="stretch", height=320)
        _render_confidence(df)
    else:
        st.info("No attendance rows to review.")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Discard", width="stretch", key="attendance_discard"):
            _clear_pending_attendance()
            st.rerun()

    with col2:
        if st.button(
            "Confirm & Save",
            width="stretch",
            type="primary",
            key="attendance_confirm",
            disabled=not logs,
        ):
            try:
                saved = create_attendance(logs)
            except DatabaseError:
                st.error("Attendance could not be saved. Please try again.")
                return
            except ValueError:
                st.error("Attendance data is invalid. Please re-run the analysis.")
                return

            if saved:
                st.session_state["attendance_saved_banner"] = (
                    f"Attendance logged for {len(saved)} student(s)"
                )
            else:
                st.session_state["attendance_saved_banner"] = (
                    "This attendance session was already saved"
                )
            _clear_pending_attendance()
            st.rerun()


@st.dialog("Attendance Reports")
def attendance_result_dialog(df, logs, subject_name=None):
    show_attendance_result(df, logs, subject_name)
