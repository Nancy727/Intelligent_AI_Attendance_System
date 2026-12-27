import streamlit as st


def logout() -> None:
    """Clear all session data for the signed-in user."""
    for key in (
        "student_data",
        "teacher_data",
        "attendance_images",
        "voice_attendance_results",
        "voice_attendance_subject",
        "_last_camera_signature",
        "_processed_upload_ids",
        "_pending_face_embedding",
    ):
        st.session_state.pop(key, None)

    st.session_state["is_logged_in"] = False
    st.session_state["user_role"] = None
    st.session_state["login_type"] = None


def render_sidebar(active_portal=None) -> None:
    """Render the shared navigation sidebar.

    ``active_portal`` is one of None (home), "student" or "teacher".
    """
    with st.sidebar:
        st.markdown("<div class='sidebar-brand'>GazeHum</div>", unsafe_allow_html=True)
        st.caption("Intelligent AI Attendance")
        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

        portals = [
            ("Home", None),
            ("Student Portal", "student"),
            ("Teacher Portal", "teacher"),
        ]
        for label, portal in portals:
            is_active = active_portal == portal
            if st.button(
                label,
                key=f"sidebar_{portal or 'home'}",
                type="primary" if is_active else "tertiary",
                width="stretch",
            ):
                if portal is None:
                    logout()
                elif (
                    st.session_state.get("user_role") == portal
                    and st.session_state.get("is_logged_in")
                ):
                    st.session_state["login_type"] = portal
                else:
                    logout()
                    st.session_state["login_type"] = portal
                st.rerun()

        user_name = None
        user_role = st.session_state.get("user_role")
        if user_role == "student" and st.session_state.get("student_data"):
            user_name = st.session_state.student_data.get("name")
        elif user_role == "teacher" and st.session_state.get("teacher_data"):
            teacher = st.session_state.teacher_data
            user_name = teacher.get("name") or teacher.get("username")

        if user_name:
            st.markdown("---")
            st.caption("Signed in as")
            st.markdown(f"**{user_name}**")
            if st.button("Log out", key="sidebar_logout", width="stretch", type="secondary"):
                logout()
                st.rerun()

        st.markdown("---")
        st.caption(
            "Biometric data (face and voice embeddings) is used only for attendance "
            "verification. Students can delete their profile and biometric data from "
            "the student dashboard."
        )
