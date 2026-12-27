import streamlit as st

from src.database.db import DatabaseError, create_attendance


def _clear_pending_attendance() -> None:
    for key in (
        "attendance_images",
        "voice_attendance_results",
        "voice_attendance_subject",
        "_last_camera_signature",
        "_processed_upload_ids",
    ):
        st.session_state.pop(key, None)


def show_attendance_result(df, logs, subject_name=None):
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
        st.dataframe(df, hide_index=True, width="stretch", height=320)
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
                st.toast(f"Attendance saved for {len(saved)} student(s)")
            else:
                st.info("This attendance session was already saved. No duplicates were added.")
            _clear_pending_attendance()
            st.rerun()


@st.dialog("Attendance Reports")
def attendance_result_dialog(df, logs, subject_name=None):
    show_attendance_result(df, logs, subject_name)
