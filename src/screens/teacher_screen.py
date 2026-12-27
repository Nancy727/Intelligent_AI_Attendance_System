import logging
import re
from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st

from src.components.dialog_add_photo import add_photos_dialog
from src.components.dialog_attendance_results import attendance_result_dialog
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.dialog_voice_attendance import voice_attendance_dialog
from src.components.footer import footer_dashboard
from src.components.header import header_dashboard
from src.components.sidebar import logout, render_sidebar
from src.components.subject_card import subject_card
from src.database.db import (
    DatabaseError,
    DuplicateError,
    check_teacher_exists,
    create_teacher,
    get_attendance_for_teacher,
    get_enrolled_students,
    get_teacher_subjects,
    teacher_login,
    utc_now_iso,
)
from src.ui.base_layout import style_background_dashboard, style_base_layout

logger = logging.getLogger(__name__)

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")


def render_teacher_skeletons(count=3):
    cols = st.columns(3)
    for index in range(count):
        with cols[index % 3]:
            st.markdown(
                """
                <div class="academic-card" style="margin-bottom: 1rem; min-height: 140px;">
                    <div style="position:relative; z-index:1;">
                        <div class="ui-skeleton ui-skeleton-line" style="width: 32%; height: 1.2rem; margin-bottom: 0.85rem;"></div>
                        <div class="ui-skeleton ui-skeleton-line" style="width: 68%; height: 1.45rem; margin-bottom: 0.7rem;"></div>
                        <div class="ui-skeleton ui-skeleton-line" style="width: 48%; margin-bottom: 1rem;"></div>
                        <div class="ui-skeleton ui-skeleton-line" style="width: 100%; height: 2.6rem; border-radius: 14px;"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def teacher_screen():
    style_background_dashboard()
    style_base_layout()
    render_sidebar(active_portal="teacher")

    if "teacher_data" in st.session_state:
        teacher_dashboard()
    elif st.session_state.get("teacher_login_type", "login") == "register":
        teacher_screen_register()
    else:
        teacher_screen_login()


def _logout_row():
    with st.container(border=True):
        c1, c2 = st.columns([2, 1], vertical_alignment="center", gap="large")
        with c1:
            header_dashboard()
        with c2:
            if st.button("Go back to Home", type="secondary", key="teacher_back_home", width="stretch"):
                logout()
                st.rerun()


def teacher_dashboard():
    teacher_data = st.session_state.teacher_data
    teacher_loading_placeholder = st.empty()
    with teacher_loading_placeholder.container():
        render_teacher_skeletons()

    try:
        subjects_snapshot = get_teacher_subjects(teacher_data["teacher_id"])
    except DatabaseError:
        teacher_loading_placeholder.empty()
        st.error("Could not load your dashboard data. Please refresh the page and try again.")
        return
    teacher_loading_placeholder.empty()

    total_subjects = len(subjects_snapshot)
    total_students = sum(sub.get("total_students", 0) for sub in subjects_snapshot)
    total_classes = sum(sub.get("total_classes", 0) for sub in subjects_snapshot)

    with st.container(border=True):
        c1, c2 = st.columns([2, 1], vertical_alignment="center", gap="large")
        with c1:
            header_dashboard()
        with c2:
            st.subheader(f"Welcome, {teacher_data.get('name') or teacher_data['username']}")
            st.caption("Your teaching workspace is ready.")
            if st.button("Logout", type="secondary", key="teacher_logout_btn", width="stretch"):
                logout()
                st.rerun()

    metric_cols = st.columns(3)
    metric_cols[0].metric("Subjects", total_subjects)
    metric_cols[1].metric("Students", total_students)
    metric_cols[2].metric("Classes", total_classes)

    st.markdown("<div style='height: 0.35rem;'></div>", unsafe_allow_html=True)

    if "current_teacher_tab" not in st.session_state:
        st.session_state.current_teacher_tab = "take_attendance"

    with st.container(border=True):
        tab1, tab2, tab3 = st.columns(3)

        with tab1:
            type1 = "primary" if st.session_state.current_teacher_tab == "take_attendance" else "tertiary"
            if st.button("Take Attendance", type=type1, width="stretch", key="tab_take_attendance"):
                st.session_state.current_teacher_tab = "take_attendance"
                st.rerun()

        with tab2:
            type2 = "primary" if st.session_state.current_teacher_tab == "manage_subjects" else "tertiary"
            if st.button("Manage Subjects", type=type2, width="stretch", key="tab_manage_subjects"):
                st.session_state.current_teacher_tab = "manage_subjects"
                st.rerun()

        with tab3:
            type3 = "primary" if st.session_state.current_teacher_tab == "attendance_records" else "tertiary"
            if st.button("Attendance Records", type=type3, width="stretch", key="tab_attendance_records"):
                st.session_state.current_teacher_tab = "attendance_records"
                st.rerun()

    st.divider()

    if st.session_state.current_teacher_tab == "take_attendance":
        teacher_tab_take_attendance()
    elif st.session_state.current_teacher_tab == "manage_subjects":
        teacher_tab_manage_subjects()
    elif st.session_state.current_teacher_tab == "attendance_records":
        teacher_tab_attendance_records()

    footer_dashboard()


def _run_face_analysis(subject_id, subject_name):
    # Heavy ML libraries (dlib, scikit-learn) load only when needed.
    from src.pipelines.face_pipeline import predict_attendance

    all_detected_ids = {}
    total_faces = 0

    with st.spinner("Deep scanning classroom photos..."):
        for idx, img in enumerate(st.session_state.attendance_images):
            try:
                img_np = np.array(img.convert("RGB"))
                detected, _, num_faces = predict_attendance(img_np)
            except Exception:
                logger.exception("Face analysis failed for photo %s", idx + 1)
                st.warning(f"Photo {idx + 1} could not be analyzed and was skipped.")
                continue

            total_faces += num_faces
            for sid in detected.keys():
                all_detected_ids.setdefault(int(sid), []).append(f"Photo {idx + 1}")

        try:
            enrolled_students = get_enrolled_students(subject_id)
        except DatabaseError:
            st.error("Could not load enrolled students. Please try again.")
            return

        if not enrolled_students:
            st.warning("No students are enrolled in this course.")
            return

        if total_faces == 0:
            st.warning(
                "No faces were detected in the added photos. Use clearer, well-lit group photos."
            )

        results, attendance_to_log = [], []
        current_timestamp = utc_now_iso()

        for node in enrolled_students:
            student = node["students"]
            sources = all_detected_ids.get(int(student["student_id"]), [])
            is_present = len(sources) > 0

            results.append(
                {
                    "Name": student["name"],
                    "ID": student["student_id"],
                    "Matched In": ", ".join(sources) if is_present else "-",
                    "Status": "✅ Present" if is_present else "❌ Absent",
                }
            )
            attendance_to_log.append(
                {
                    "student_id": student["student_id"],
                    "subject_id": subject_id,
                    "recorded_at": current_timestamp,
                    "is_present": bool(is_present),
                }
            )

    attendance_result_dialog(pd.DataFrame(results), attendance_to_log, subject_name)


def teacher_tab_take_attendance():
    teacher_id = st.session_state.teacher_data["teacher_id"]
    st.header("Take AI Attendance")

    if "attendance_images" not in st.session_state:
        st.session_state.attendance_images = []

    try:
        subjects = get_teacher_subjects(teacher_id)
    except DatabaseError:
        st.error("Could not load your subjects. Please try again.")
        return

    if not subjects:
        st.info("You have not created any subjects yet. Open Manage Subjects to create one.")
        return

    subject_options = {f"{s['name']} - {s['subject_code']}": s for s in subjects}

    with st.container(border=True):
        col1, col2 = st.columns([3, 1], vertical_alignment="bottom")

        with col1:
            selected_subject_label = st.selectbox(
                "Select Subject", options=list(subject_options.keys()), key="attendance_subject"
            )

        with col2:
            if st.button("Add Photos", type="primary", width="stretch", key="open_add_photos"):
                add_photos_dialog()

    selected_subject = subject_options[selected_subject_label]
    selected_subject_id = selected_subject["subject_id"]
    selected_subject_name = selected_subject["name"]

    if st.session_state.attendance_images:
        st.markdown("#### Added Photos")
        gallery_cols = st.columns(4)
        for idx, img in enumerate(st.session_state.attendance_images):
            with gallery_cols[idx % 4]:
                st.image(img, width="stretch", caption=f"Photo {idx + 1}")

    has_photos = bool(st.session_state.attendance_images)

    with st.container(border=True):
        c1, c2, c3 = st.columns(3)

        with c1:
            if st.button(
                "Clear all photos",
                width="stretch",
                type="tertiary",
                disabled=not has_photos,
                key="clear_all_photos",
            ):
                st.session_state.attendance_images = []
                st.session_state.pop("_last_camera_signature", None)
                st.session_state.pop("_processed_upload_ids", None)
                st.rerun()

        with c2:
            if st.button(
                "Run Face Analysis",
                width="stretch",
                type="secondary",
                disabled=not has_photos,
                key="run_face_analysis",
            ):
                _run_face_analysis(selected_subject_id, selected_subject_name)

        with c3:
            if st.button(
                "Use Voice Attendance", type="primary", width="stretch", key="open_voice_attendance"
            ):
                voice_attendance_dialog(selected_subject_id, selected_subject_name)


def teacher_tab_manage_subjects():
    teacher_id = st.session_state.teacher_data["teacher_id"]
    col1, col2 = st.columns([2, 1], vertical_alignment="center")
    with col1:
        st.header("Manage Subjects")

    with col2:
        if st.button("Create New Subject", width="stretch", type="primary", key="open_create_subject"):
            create_subject_dialog(teacher_id)

    try:
        subjects = get_teacher_subjects(teacher_id)
    except DatabaseError:
        st.error("Could not load your subjects. Please try again.")
        return

    if not subjects:
        st.info("No subjects yet. Create your first subject to start taking attendance.")
        return

    cols = st.columns(2)
    for i, sub in enumerate(subjects):
        stats = [
            ("🫂", "Students", sub["total_students"]),
            ("🕰️", "Classes", sub["total_classes"]),
        ]

        def sub_footer(sub=sub):
            if st.button(
                f"Share code: {sub['name']}",
                key=f"share_{sub['subject_code']}",
                width="stretch",
            ):
                share_subject_dialog(sub["name"], sub["subject_code"])

            student_names = sub.get("student_names") or []
            with st.expander(f"Enrolled students ({len(student_names)})"):
                if not student_names:
                    st.caption("No students enrolled yet. Share the class code to invite students.")
                else:
                    for name in student_names:
                        st.markdown(f"- {name}")

        with cols[i % 2]:
            subject_card(
                name=sub["name"],
                code=sub["subject_code"],
                section=sub.get("section"),
                stats=stats,
                footer_callback=sub_footer,
            )


def teacher_tab_attendance_records():
    st.header("Attendance Records")

    teacher_id = st.session_state.teacher_data["teacher_id"]

    try:
        records = get_attendance_for_teacher(teacher_id)
    except DatabaseError:
        st.error("Could not load attendance records. Please try again.")
        return

    if not records:
        st.info(
            "No attendance records yet. Take attendance from the Take Attendance tab to see "
            "reports here."
        )
        return

    data = []
    for record in records:
        ts = record.get("recorded_at")
        try:
            parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00")) if ts else None
        except ValueError:
            parsed = None

        data.append(
            {
                "session": str(ts),
                "time": parsed,
                "Time": parsed.strftime("%Y-%m-%d %I:%M %p") if parsed else "N/A",
                "Subject": record["subjects"]["name"],
                "Subject Code": record["subjects"]["subject_code"],
                "Student": (record.get("students") or {}).get("name", "Unknown"),
                "Status": "✅ Present" if record.get("is_present") else "❌ Absent",
                "is_present": bool(record.get("is_present", False)),
            }
        )

    df = pd.DataFrame(data)
    df["time"] = pd.to_datetime(df["time"], errors="coerce", utc=True)

    with st.container(border=True):
        f1, f2, f3 = st.columns([2, 2, 2])
        with f1:
            subject_choices = ["All subjects"] + sorted(df["Subject"].unique().tolist())
            selected_subject = st.selectbox(
                "Filter by subject", subject_choices, key="records_subject_filter"
            )
        with f2:
            date_choices = ["All dates"] + sorted(
                {value.strftime("%Y-%m-%d") for value in df["time"].dropna()}, reverse=True
            )
            selected_date = st.selectbox(
                "Filter by date", date_choices, key="records_date_filter"
            )
        with f3:
            search = st.text_input(
                "Search student", placeholder="Student name", key="records_search"
            )

    filtered = df.copy()
    if selected_subject != "All subjects":
        filtered = filtered[filtered["Subject"] == selected_subject]
    if selected_date != "All dates":
        filtered = filtered[filtered["time"].dt.strftime("%Y-%m-%d") == selected_date]
    if search.strip():
        filtered = filtered[
            filtered["Student"].str.contains(search.strip(), case=False, na=False)
        ]

    if filtered.empty:
        st.info("No attendance records match the selected filters.")
        return

    present_count = int(filtered["is_present"].sum())
    total_count = len(filtered)
    rate = round((present_count / total_count) * 100, 1) if total_count else 0.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Records", total_count)
    m2.metric("Present", present_count)
    m3.metric("Attendance rate", f"{rate}%")

    summary = (
        filtered.groupby(["session", "Time", "Subject", "Subject Code"])
        .agg(Present_Count=("is_present", "sum"), Total_Count=("is_present", "count"))
        .reset_index()
    )
    summary["Attendance Stats"] = (
        "✅ "
        + summary["Present_Count"].astype(str)
        + " / "
        + summary["Total_Count"].astype(str)
        + " students"
    )
    summary["Attendance %"] = (summary["Present_Count"] / summary["Total_Count"] * 100).round(1)
    summary = summary.sort_values(by="session", ascending=False)

    with st.container(border=True):
        st.subheader("Session summary")
        st.dataframe(
            summary[["Time", "Subject", "Subject Code", "Attendance Stats", "Attendance %"]],
            width="stretch",
            hide_index=True,
        )
        chart_df = summary.sort_values(by="session").copy()
        chart_df["Session"] = chart_df["Time"] + " · " + chart_df["Subject Code"]
        st.bar_chart(chart_df[["Session", "Attendance %"]].set_index("Session"), height=240)

    with st.container(border=True):
        st.subheader("Student attendance details")
        st.dataframe(
            filtered[["Time", "Subject", "Subject Code", "Student", "Status"]],
            width="stretch",
            hide_index=True,
        )


def login_teacher(username, password):
    username = (username or "").strip()
    if not username or not password:
        return False

    try:
        teacher = teacher_login(username, password)
    except DatabaseError:
        st.error("Login failed because the database is unavailable. Please try again.")
        return False

    if teacher:
        st.session_state.user_role = "teacher"
        st.session_state.teacher_data = teacher
        st.session_state.is_logged_in = True
        st.session_state.teacher_login_type = "login"
        return True

    return False


def teacher_screen_login():
    _logout_row()

    notice = st.session_state.pop("teacher_login_notice", None)
    if notice:
        st.success(notice)

    st.header("Login using password", text_alignment="center")

    with st.container(border=True):
        teacher_username = st.text_input("Enter username", placeholder="ananyaroy", max_chars=50)
        teacher_pass = st.text_input("Enter password", type="password", placeholder="Enter password")

        st.divider()

        btnc1, btnc2 = st.columns(2)

        with btnc1:
            if st.button("Login", width="stretch", key="teacher_login_btn", type="primary"):
                if login_teacher(teacher_username, teacher_pass):
                    st.toast("Welcome back!", icon="👋")
                    st.rerun()
                else:
                    st.error("Invalid username or password. Please try again.")

        with btnc2:
            if st.button("Register Instead", type="secondary", width="stretch", key="go_register"):
                st.session_state.teacher_login_type = "register"
                st.rerun()

    footer_dashboard()


def register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm):
    username = (teacher_username or "").strip()
    name = (teacher_name or "").strip()

    if not username or not name or not teacher_pass:
        return False, "All fields are required!"
    if not USERNAME_PATTERN.match(username):
        return False, "Username must be 3-50 characters using letters, numbers, '.', '_' or '-'."
    if len(teacher_pass) < 8:
        return False, "Password must be at least 8 characters."
    if teacher_pass != teacher_pass_confirm:
        return False, "Passwords do not match."

    try:
        if check_teacher_exists(username):
            return False, "Username already taken"
        create_teacher(username, teacher_pass, name)
    except DuplicateError:
        return False, "Username already taken"
    except DatabaseError:
        return False, "Account could not be created. Please try again."
    except ValueError as exc:
        return False, str(exc)

    return True, "Account created successfully! Please log in."


def teacher_screen_register():
    _logout_row()

    st.header("Register your teacher profile")

    with st.container(border=True):
        teacher_username = st.text_input("Enter username", placeholder="ananyaroy", max_chars=50)
        teacher_name = st.text_input("Enter name", placeholder="Ananya Roy", max_chars=100)
        teacher_pass = st.text_input("Enter password", type="password", placeholder="At least 8 characters")
        teacher_pass_confirm = st.text_input(
            "Confirm your password", type="password", placeholder="Enter password again"
        )

        st.divider()

        btnc1, btnc2 = st.columns(2)

        with btnc1:
            if st.button("Register now", width="stretch", key="teacher_register_btn", type="primary"):
                success, message = register_teacher(
                    teacher_username, teacher_name, teacher_pass, teacher_pass_confirm
                )
                if success:
                    st.session_state["teacher_login_notice"] = message
                    st.session_state.teacher_login_type = "login"
                    st.rerun()
                else:
                    st.error(message)

        with btnc2:
            if st.button("Login Instead", type="secondary", width="stretch", key="go_login"):
                st.session_state.teacher_login_type = "login"
                st.rerun()

    footer_dashboard()
