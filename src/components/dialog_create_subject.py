import re

import streamlit as st

from src.database.db import DatabaseError, DuplicateError, create_subject

SUBJECT_CODE_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9_-]{1,19}$")


@st.dialog("Create New Subject")
def create_subject_dialog(teacher_id):
    st.write("Enter the details of the new subject.")
    sub_code = st.text_input("Subject Code", placeholder="CS101", max_chars=20)
    sub_name = st.text_input(
        "Subject Name", placeholder="Introduction to Computer Science", max_chars=100
    )
    sub_section = st.text_input("Section", placeholder="A", max_chars=10)

    if st.button("Create Subject Now", type="primary", width="stretch", key="create_subject_btn"):
        code = (sub_code or "").strip().upper()
        name = (sub_name or "").strip()
        section = (sub_section or "").strip()

        if not code or not name or not section:
            st.warning("Please fill all the fields.")
            return
        if not SUBJECT_CODE_PATTERN.match(code):
            st.warning(
                "Subject code must be 2-20 characters using letters, numbers, '-' or '_'."
            )
            return
        if len(name) < 2:
            st.warning("Subject name is too short.")
            return

        try:
            create_subject(code, name, section, teacher_id)
        except DuplicateError as exc:
            st.warning(str(exc))
            return
        except ValueError as exc:
            st.warning(str(exc))
            return
        except DatabaseError:
            st.error("Could not create the subject. Please try again.")
            return

        st.toast("Subject created successfully!")
        st.rerun()
