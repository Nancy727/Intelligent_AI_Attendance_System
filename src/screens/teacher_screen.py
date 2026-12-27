import importlib.util
import logging
import re
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import streamlit as st

from src.components.charts import attendance_trend_chart, hourly_checkin_chart
from src.components.confidence import badge
from src.components.dialog_add_photo import add_photos_dialog
from src.components.dialog_attendance_results import attendance_result_dialog
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.dialog_voice_attendance import voice_attendance_dialog
from src.components.empty_state import empty_state
from src.components.footer import footer_dashboard
from src.components.header import header_dashboard
from src.components.hud import render_hud
from src.components.password_field import password_field
from src.components.sidebar import fill_sidebar_stats, logout, render_sidebar
from src.components.stepper import render_stepper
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
from src.ui.styles import style_background_dashboard, style_base_layout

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


def _sidebar_stats_for_teacher(records):
    """Compute quick stats from already loaded attendance records."""
    if records is None:
        return None, None, None

    present = [r for r in records if r.get("is_present")]
    today = datetime.now(timezone.utc).date()
    present_days = set()
    present_today = 0
    last_verified = None
    for record in present:
        ts = record.get("recorded_at")
        try:
            parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00")) if ts else None
        except ValueError:
            parsed = None
        if parsed is None:
            continue
        present_days.add(parsed.date())
        if parsed.date() == today:
            present_today += 1
        if last_verified is None or parsed > last_verified:
            last_verified = parsed

    streak = 0
    if present_days:
        cursor = today if today in present_days else today.fromordinal(today.toordinal() - 1)
        while cursor in present_days:
            streak += 1
            cursor = cursor.fromordinal(cursor.toordinal() - 1)

    last_text = last_verified.strftime("%d %b, %I:%M %p UTC") if last_verified else None
    return present_today, streak, last_text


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
    try:
        attendance_snapshot = get_attendance_for_teacher(teacher_data["teacher_id"])
    except DatabaseError:
        attendance_snapshot = None
    teacher_loading_placeholder.empty()

    render_hud(camera_active=bool(st.session_state.get("attendance_images")))

    saved_banner = st.session_state.pop("attendance_saved_banner", None)
    if saved_banner:
        st.markdown(
            f"<div class='gh-celebrate'><div class='gh-check'>✓</div>"
            f"<div><div class='gh-empty-title'>{saved_banner}</div>"
            "<div class='gh-empty-hint'>Attendance logged and synced to the database.</div></div></div>",
            unsafe_allow_html=True,
        )
        st.toast(saved_banner, icon="🎉")

    fill_sidebar_stats(*_sidebar_stats_for_teacher(attendance_snapshot))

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
        tab1, tab2, tab3, tab4 = st.columns(4)
        tabs = (
            (tab1, "take_attendance", "Mark Attendance", "tab_take_attendance"),
            (tab2, "manage_subjects", "Manage Subjects", "tab_manage_subjects"),
            (tab3, "attendance_records", "Attendance Logs", "tab_attendance_records"),
            (tab4, "system_health", "System Health", "tab_system_health"),
        )
        for col, mode, label, key in tabs:
            with col:
                kind = "primary" if st.session_state.current_teacher_tab == mode else "tertiary"
                if st.button(label, type=kind, width="stretch", key=key):
                    st.session_state.current_teacher_tab = mode
                    st.rerun()

    st.divider()

    current_tab = st.session_state.current_teacher_tab
    if current_tab == "take_attendance":
        teacher_tab_take_attendance()
    elif current_tab == "manage_subjects":
        teacher_tab_manage_subjects()
    elif current_tab == "attendance_records":
        teacher_tab_attendance_records(attendance_snapshot)
    elif current_tab == "system_health":
        teacher_tab_system_health()

    footer_dashboard()


def _run_face_analysis(subject_id, subject_name):
    # Heavy ML libraries (dlib, scikit-learn) load only when needed.
    from src.pipelines.face_pipeline import predict_attendance_scored

    images = st.session_state.get("attendance_images") or []
    if not images:
        st.warning("Add at least one classroom photo before running the analysis.")
        return

    render_stepper(active=0)

    all_detected_ids = {}
    face_scores = {}
    total_faces = 0
    results, attendance_to_log = [], []

    with st.spinner("Deep scanning classroom photos..."):
        for idx, img in enumerate(images):
            try:
                img_np = np.array(img.convert("RGB"))
                detected_scores, _, num_faces = predict_attendance_scored(img_np)
            except Exception:
                logger.exception("Face analysis failed for photo %s", idx + 1)
                st.warning(f"Photo {idx + 1} could not be analyzed and was skipped.")
                continue

            total_faces += num_faces
            for sid, confidence in detected_scores.items():
                sid = int(sid)
                all_detected_ids.setdefault(sid, []).append(f"Photo {idx + 1}")
                face_scores[sid] = max(float(confidence), face_scores.get(sid, 0.0))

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

        current_timestamp = utc_now_iso()

        for node in enrolled_students:
            student = node["students"]
            sources = all_detected_ids.get(int(student["student_id"]), [])
            is_present = len(sources) > 0

            confidence = face_scores.get(int(student["student_id"]), 0.0)
            results.append(
                {
                    "Name": student["name"],
                    "ID": student["student_id"],
                    "Matched In": ", ".join(sources) if is_present else "-",
                    "Face Match %": f"{confidence:.0f}%" if is_present else "-",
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

    if not results:
        st.warning("No attendance results could be built. Please try again.")
        return

    attendance_result_dialog(pd.DataFrame(results), attendance_to_log, subject_name)


def teacher_tab_take_attendance():
    teacher_id = st.session_state.teacher_data["teacher_id"]
    st.header("Take AI Attendance")
    render_stepper(active=0)

    if "attendance_images" not in st.session_state:
        st.session_state.attendance_images = []

    try:
        subjects = get_teacher_subjects(teacher_id)
    except DatabaseError:
        st.error("Could not load your subjects. Please try again.")
        return

    if not subjects:
        empty_state(
            "No subjects yet",
            "Create a subject in Manage Subjects, then come back to mark attendance.",
            icon="📚",
        )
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
    else:
        empty_state(
            "Position face inside the frame to begin",
            "Add classroom photos, or open voice attendance to start the pipeline.",
            icon="📸",
        )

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
        empty_state(
            "Create your first subject",
            "Each subject gets a unique code and QR link for students to join.",
            icon="📚",
        )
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


def teacher_tab_attendance_records(records):
    st.header("Attendance Records")

    if records is None:
        st.error("Could not load attendance records. Please try again.")
        return

    if not records:
        empty_state(
            "No attendance logs yet",
            "Run face or voice attendance from Mark Attendance to see reports here.",
            icon="🗂️",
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
        empty_state(
            "No matching records",
            "Try another subject, date, or student name.",
            icon="🔎",
        )
        return

    present_count = int(filtered["is_present"].sum())
    total_count = len(filtered)
    rate = round((present_count / total_count) * 100, 1) if total_count else 0.0

    m1, m2, m3 = st.columns(3)
    m1.metric("Records", total_count)
    m2.metric("Present", present_count)
    m3.metric("Attendance rate", f"{rate}%")

    st.markdown(
        f"<div style='margin:.25rem 0 .5rem;'>"
        f"{badge(f'Present ✓  {present_count}')} "
        f"{badge(f'Absent ✗  {total_count - present_count}', ok=False)} "
        f"{badge(f'Attendance {rate}%')}"
        "</div>",
        unsafe_allow_html=True,
    )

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
        title_col, export_col = st.columns([3, 1], vertical_alignment="bottom")
        with title_col:
            st.subheader("Session summary")
        with export_col:
            export_df = filtered[["Time", "Subject", "Subject Code", "Student", "Status"]].copy()
            st.download_button(
                "Export CSV",
                data=export_df.to_csv(index=False).encode("utf-8"),
                file_name="gazehum_attendance.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
                key="export_attendance_csv",
            )
        st.dataframe(
            summary[["Time", "Subject", "Subject Code", "Attendance Stats", "Attendance %"]],
            width="stretch",
            hide_index=True,
        )
        chart_cols = st.columns(2)
        with chart_cols[0]:
            st.plotly_chart(
                hourly_checkin_chart(filtered),
                width="stretch",
                config={"displayModeBar": False},
                key="records_hourly_chart",
            )
        with chart_cols[1]:
            st.plotly_chart(
                attendance_trend_chart(filtered),
                width="stretch",
                config={"displayModeBar": False},
                key="records_trend_chart",
            )

    with st.container(border=True):
        st.subheader("Student attendance details")
        st.dataframe(
            filtered[["Time", "Subject", "Subject Code", "Student", "Status"]],
            width="stretch",
            hide_index=True,
        )


def teacher_tab_system_health():
    """Read-only health check. It never changes backend state."""
    st.header("System Health")
    st.caption("Live checks for the database, face engine, and voice engine.")

    face_ok = bool(importlib.util.find_spec("dlib")) and bool(
        importlib.util.find_spec("face_recognition_models")
    )
    voice_ok = all(
        bool(importlib.util.find_spec(name)) for name in ("resemblyzer", "librosa", "torch")
    )

    checks = (
        ("Face Engine (dlib)", face_ok, "Ready" if face_ok else "Missing packages"),
        ("Voice Engine (resemblyzer)", voice_ok, "Ready" if voice_ok else "Missing packages"),
    )

    with st.container(border=True):
        for name, ok, state in checks:
            state_badge = badge(f"{'✓' if ok else '!'} {state}", ok=ok, warn=not ok)
            st.markdown(
                "<div class='gh-stat-card' style='margin-bottom:.45rem;'>"
                f"<span class='gh-stat-label' style='font-size:.85rem;color:#0f172a;font-weight:700;'>"
                f"{name}</span>{state_badge}</div>",
                unsafe_allow_html=True,
            )
        st.caption(
            "The face and voice engines load on first use. The first scan can take a few seconds "
            "while the models start."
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
    render_hud()

    notice = st.session_state.pop("teacher_login_notice", None)
    if notice:
        st.success(notice)

    st.header("Login using password", text_alignment="center")

    with st.container(border=True):
        teacher_username = st.text_input("Enter username", placeholder="ananyaroy", max_chars=50)
        teacher_pass = password_field(
            "Enter password", placeholder="Enter password", key="teacher_login_password"
        )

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
    render_hud()

    st.header("Register your teacher profile")

    with st.container(border=True):
        teacher_username = st.text_input("Enter username", placeholder="ananyaroy", max_chars=50)
        teacher_name = st.text_input("Enter name", placeholder="Ananya Roy", max_chars=100)
        teacher_pass = password_field(
            "Enter password", placeholder="At least 8 characters", key="teacher_register_password"
        )
        teacher_pass_confirm = password_field(
            "Confirm your password",
            placeholder="Enter password again",
            key="teacher_register_confirm",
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
