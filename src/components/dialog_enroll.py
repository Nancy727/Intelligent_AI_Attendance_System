import streamlit as st

from src.database.db import (
    DatabaseError,
    DuplicateError,
    enroll_student_to_subject,
    get_subject_by_code,
)


@st.dialog("Enroll in Subject")
def enroll_dialog():
    st.write("Enter the subject code provided by your teacher to enroll.")
    join_code = st.text_input("Subject Code", placeholder="Eg. CS101", max_chars=20)

    if st.button("Enroll now", type="primary", width="stretch", key="enroll_now"):
        code = (join_code or "").strip()
        if not code:
            st.warning("Please enter a subject code.")
            return
        try:
            subject = get_subject_by_code(code)
            if not subject:
                st.error("Subject code not found. Check the code and try again.")
                return
            student_id = st.session_state.student_data["student_id"]
            enroll_student_to_subject(student_id, subject["subject_id"])
        except DatabaseError:
            st.error("Enrollment failed. Please try again.")
            return
        except (DuplicateError, ValueError) as exc:
            st.warning(str(exc))
            return
        st.toast(f"Enrolled in {subject['name']}")
        st.rerun()
