from pathlib import Path

import streamlit as st

from src.components.footer import footer_home
from src.components.header import header_home
from src.components.sidebar import render_sidebar
from src.ui.assets import data_uri_for_file
from src.ui.styles import style_background_home, style_base_layout

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
STUDENT_MASCOT = ASSETS_DIR / "mascot_student.png"
TEACHER_MASCOT = ASSETS_DIR / "mascot_teacher.png"


def home_screen():
    style_background_home()
    style_base_layout()
    render_sidebar(active_portal=None)

    header_home()

    col1, col2 = st.columns(2, gap="large")

    with col1:
        with st.container(border=True):
            st.markdown("<div class='academic-pill'>Student Portal</div>", unsafe_allow_html=True)
            student_uri = data_uri_for_file(str(STUDENT_MASCOT))
            if student_uri:
                st.markdown(
                    f"<img src='{student_uri}' width='120' alt='Student mascot' "
                    "style='display:block;'/>",
                    unsafe_allow_html=True,
                )
            st.subheader("I'm a Student")
            st.write("Check your attendance and enroll in subjects.")
            if st.button("Open Student Portal", type="primary", width="stretch", key="home_student"):
                st.session_state["login_type"] = "student"
                st.rerun()

    with col2:
        with st.container(border=True):
            st.markdown("<div class='academic-pill'>Teacher Portal</div>", unsafe_allow_html=True)
            teacher_uri = data_uri_for_file(str(TEACHER_MASCOT))
            if teacher_uri:
                st.markdown(
                    f"<img src='{teacher_uri}' width='145' alt='Teacher mascot' "
                    "style='display:block;'/>",
                    unsafe_allow_html=True,
                )
            st.subheader("I'm a Teacher")
            st.write("Create subjects and take face or voice attendance.")
            if st.button("Open Teacher Portal", type="primary", width="stretch", key="home_teacher"):
                st.session_state["login_type"] = "teacher"
                st.rerun()

    footer_home()
