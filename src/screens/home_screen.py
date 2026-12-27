from pathlib import Path

import streamlit as st

from src.components.footer import footer_home
from src.components.header import header_home
from src.components.sidebar import render_sidebar
from src.ui.base_layout import style_background_home, style_base_layout

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
STUDENT_MASCOT = ASSETS_DIR / "mascot_student.png"
TEACHER_MASCOT = ASSETS_DIR / "mascot_teacher.png"


def home_screen():
    style_background_home()
    style_base_layout()
    render_sidebar(active_portal=None)

    header_home()

    st.markdown(
        "<p class='academic-muted' style='text-align:center; margin-top:0.5rem;'>"
        "Choose the portal that matches your role. The experience is optimized for "
        "focus, clarity, and fast access on laptops and tablets.</p>",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 0.25rem;'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="large")

    with col1:
        with st.container(border=True):
            st.markdown("<div class='academic-pill'>Student Portal</div>", unsafe_allow_html=True)
            if STUDENT_MASCOT.exists():
                st.image(str(STUDENT_MASCOT), width=120)
            st.subheader("I'm a Student")
            st.write(
                "Check your attendance, enroll in subjects, and use face login in a streamlined flow."
            )
            st.markdown(
                "<ul class='academic-muted' style='padding-left: 1.1rem; margin-top: 0.75rem;'>"
                "<li>Fast FaceID access</li>"
                "<li>Subject enrollment in seconds</li>"
                "<li>Attendance summaries at a glance</li>"
                "</ul>",
                unsafe_allow_html=True,
            )
            if st.button("Open Student Portal", type="primary", width="stretch", key="home_student"):
                st.session_state["login_type"] = "student"
                st.rerun()

    with col2:
        with st.container(border=True):
            st.markdown("<div class='academic-pill'>Teacher Portal</div>", unsafe_allow_html=True)
            if TEACHER_MASCOT.exists():
                st.image(str(TEACHER_MASCOT), width=145)
            st.subheader("I'm a Teacher")
            st.write(
                "Create subjects, manage attendance, and review records from a clean classroom dashboard."
            )
            st.markdown(
                "<ul class='academic-muted' style='padding-left: 1.1rem; margin-top: 0.75rem;'>"
                "<li>Face and voice attendance workflows</li>"
                "<li>Subject and enrollment management</li>"
                "<li>Attendance records and analytics in one place</li>"
                "</ul>",
                unsafe_allow_html=True,
            )
            if st.button("Open Teacher Portal", type="primary", width="stretch", key="home_teacher"):
                st.session_state["login_type"] = "teacher"
                st.rerun()

    footer_home()
