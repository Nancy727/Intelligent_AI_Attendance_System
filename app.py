from pathlib import Path

import streamlit as st

from src.screens.home_screen import home_screen
from src.utils.logging_config import setup_logging

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "Screenshot 2026-05-15 152619.png"


def main():
    setup_logging()

    st.set_page_config(
        page_title="Intelligent AI Attendance",
        page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    if "login_type" not in st.session_state:
        st.session_state["login_type"] = None

    # Portal screens load on demand so the home page starts fast.
    portal = st.session_state["login_type"]
    if portal == "teacher":
        from src.screens.teacher_screen import teacher_screen

        teacher_screen()
    elif portal == "student":
        from src.screens.student_screen import student_screen

        student_screen()
    else:
        home_screen()

    # Deep link: /?join-code=CS101 opens the quick enrollment dialog for a
    # signed-in student. Never pull a signed-in teacher into the student portal.
    join_code = st.query_params.get("join-code")
    if join_code and st.session_state.get("login_type") != "teacher":
        if st.session_state.get("login_type") != "student":
            st.session_state["login_type"] = "student"
            st.rerun()
        if (
            st.session_state.get("is_logged_in")
            and st.session_state.get("user_role") == "student"
            and st.session_state.get("student_data")
        ):
            from src.components.dialog_auto_enroll import auto_enroll_dialog

            auto_enroll_dialog(join_code)


main()
