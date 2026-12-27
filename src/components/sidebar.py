import html

import streamlit as st

TEACHER_MODES = (
    ("take_attendance", "Mark Attendance", "how_to_reg"),
    ("manage_subjects", "Manage Subjects", "school"),
    ("attendance_records", "Attendance Logs", "history"),
    ("system_health", "System Health", "monitor_heart"),
)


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
        "_sidebar_stats_slot",
        "hud_stats",
    ):
        st.session_state.pop(key, None)

    st.session_state["is_logged_in"] = False
    st.session_state["user_role"] = None
    st.session_state["login_type"] = None


def _stat_card(label: str, value: str) -> str:
    return (
        "<div class='gh-stat-card'>"
        f"<span class='gh-stat-label'>{html.escape(label)}</span>"
        f"<span class='gh-stat-value'>{html.escape(value)}</span>"
        "</div>"
    )


def _render_stats_slot() -> None:
    slot = st.empty()
    st.session_state["_sidebar_stats_slot"] = slot
    slot.markdown(
        "<div class='gh-stat-grid'>"
        + _stat_card("Total Present Today", "—")
        + _stat_card("Streak", "—")
        + _stat_card("Last Verified", "—")
        + "</div>",
        unsafe_allow_html=True,
    )


def fill_sidebar_stats(present_today=None, streak=None, last_verified=None) -> None:
    """Update the sidebar quick stats after the screen loads real data."""
    slot = st.session_state.get("_sidebar_stats_slot")
    if slot is None:
        return
    present_text = "—" if present_today is None else str(present_today)
    streak_text = "—" if streak is None else (f"{streak} day" if streak == 1 else f"{streak} days")
    verified_text = "—" if not last_verified else str(last_verified)
    slot.markdown(
        "<div class='gh-stat-grid'>"
        + _stat_card("Total Present Today", present_text)
        + _stat_card("Streak", streak_text)
        + _stat_card("Last Verified", verified_text)
        + "</div>",
        unsafe_allow_html=True,
    )


def render_sidebar(active_portal=None) -> None:
    """Render the sidebar command center.

    ``active_portal`` is one of None (home), "student" or "teacher".
    """
    with st.sidebar:
        st.markdown("<div class='sidebar-brand'>GazeHum</div>", unsafe_allow_html=True)
        st.caption("Intelligent AI Attendance")
        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)

        st.markdown("<div class='gh-side-label'>Portals</div>", unsafe_allow_html=True)
        portals = [
            ("Home", None, None),
            ("Student Portal", "student", "face"),
            ("Teacher Portal", "teacher", "co_present"),
        ]
        for label, portal, icon in portals:
            is_active = active_portal == portal
            if st.button(
                label,
                key=f"sidebar_{portal or 'home'}",
                icon=f":material/{icon}:" if icon else ":material/home:",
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

        if active_portal == "teacher" and st.session_state.get("teacher_data"):
            st.markdown("---")
            st.markdown("<div class='gh-side-label'>Command Center</div>", unsafe_allow_html=True)
            current = st.session_state.get("current_teacher_tab", "take_attendance")
            for mode, label, icon in TEACHER_MODES:
                if st.button(
                    label,
                    key=f"sidebar_mode_{mode}",
                    icon=f":material/{icon}:",
                    type="primary" if current == mode else "secondary",
                    width="stretch",
                ):
                    st.session_state.current_teacher_tab = mode
                    st.rerun()

        user_name = None
        user_role = st.session_state.get("user_role")
        if user_role == "student" and st.session_state.get("student_data"):
            user_name = st.session_state.student_data.get("name")
        elif user_role == "teacher" and st.session_state.get("teacher_data"):
            teacher = st.session_state.teacher_data
            user_name = teacher.get("name") or teacher.get("username")

        st.markdown("---")
        st.markdown("<div class='gh-side-label'>Quick Stats</div>", unsafe_allow_html=True)
        _render_stats_slot()

        st.markdown("---")
        st.markdown("<div class='gh-side-label'>Experience</div>", unsafe_allow_html=True)
        st.toggle("Compact Mode", key="pref_compact", value=False)
        st.toggle("Show Confidence Scores", key="pref_confidence", value=True)
        st.toggle("Animations", key="pref_animations", value=True)

        if user_name:
            st.markdown("---")
            st.caption("Signed in as")
            st.markdown(f"**{user_name}**")
            if st.button(
                "Log out",
                key="sidebar_logout",
                icon=":material/logout:",
                width="stretch",
                type="secondary",
            ):
                logout()
                st.rerun()

        st.markdown("---")
        st.caption(
            "Biometric data (face and voice embeddings) is used only for attendance "
            "verification. Students can delete their profile and biometric data from "
            "the student dashboard."
        )
