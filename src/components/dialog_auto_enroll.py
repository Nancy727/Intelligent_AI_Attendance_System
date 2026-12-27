import streamlit as st

from src.database.db import (
    DatabaseError,
    enroll_student_to_subject,
    get_student_subjects,
    get_subject_by_code,
)


@st.dialog("Quick Enrollment")
def auto_enroll_dialog(subject_code):
    student_data = st.session_state.get("student_data")
    if not student_data:
        return
    student_id = student_data["student_id"]

    try:
        subject = get_subject_by_code(subject_code)
    except DatabaseError:
        st.error("Could not load the subject. Please try again later.")
        return

    if not subject:
        st.error("Subject code not found!")
        if st.button("Close", key="auto_enroll_close"):
            st.query_params.clear()
            st.rerun()
        return

    try:
        enrolled = get_student_subjects(student_id)
    except DatabaseError:
        st.error("Could not check your enrollment. Please try again later.")
        return

    if any(int(node.get("subject_id", 0)) == int(subject["subject_id"]) for node in enrolled):
        st.info("You are already enrolled in this subject.")
        if st.button("Got it!", key="auto_enroll_ok"):
            st.query_params.clear()
            st.rerun()
        return

    st.markdown(f"Would you like to enroll in **{subject['name']}**?")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("No thanks", key="auto_enroll_no", width="stretch"):
            st.query_params.clear()
            st.rerun()
    with col2:
        if st.button("Yes, enroll now!", type="primary", width="stretch", key="auto_enroll_yes"):
            try:
                enroll_student_to_subject(student_id, subject["subject_id"])
            except DatabaseError:
                st.error("Enrollment failed. Please try again.")
                return
            st.query_params.clear()
            st.toast("Joined successfully!")
            st.rerun()
