from datetime import datetime, timezone

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from src.components.confidence import confidence_ring
from src.components.dialog_enroll import enroll_dialog
from src.components.empty_state import empty_state
from src.components.footer import footer_dashboard
from src.components.header import header_dashboard
from src.components.hud import render_hud
from src.components.sidebar import fill_sidebar_stats, logout, render_sidebar
from src.components.stepper import render_stepper
from src.components.subject_card import subject_card
from src.database.db import (
    DatabaseError,
    clear_student_voice_embedding,
    create_student,
    delete_student,
    get_student_attendance,
    get_student_by_id,
    get_student_subjects,
    unenroll_student_to_subject,
)
from src.ui.styles import show_confidence_scores, style_background_dashboard, style_base_layout


def render_subject_skeletons(count=4):
    cols = st.columns(2)
    for index in range(count):
        with cols[index % 2]:
            st.markdown(
                """
                <div class="academic-card" style="margin-bottom: 1rem; min-height: 190px;">
                    <div style="position:relative; z-index:1;">
                        <div class="ui-skeleton ui-skeleton-chip" style="margin-bottom: 0.8rem;"></div>
                        <div class="ui-skeleton ui-skeleton-line" style="width: 62%; height: 1.25rem; margin-bottom: 0.75rem;"></div>
                        <div class="ui-skeleton ui-skeleton-line" style="width: 45%; margin-bottom: 1rem;"></div>
                        <div style="display:flex; gap:0.5rem; flex-wrap:wrap; margin-bottom:0.9rem;">
                            <div class="ui-skeleton ui-skeleton-line" style="width: 7rem;"></div>
                            <div class="ui-skeleton ui-skeleton-line" style="width: 7.4rem;"></div>
                        </div>
                        <div class="ui-skeleton ui-skeleton-line" style="width: 100%; height: 2.8rem; border-radius: 14px;"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _student_sidebar_stats(logs):
    present = [log for log in logs if log.get("is_present")]
    today = datetime.now(timezone.utc).date()
    days = set()
    present_today = 0
    last_verified = None
    for log in present:
        ts = log.get("recorded_at")
        try:
            parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00")) if ts else None
        except ValueError:
            parsed = None
        if parsed is None:
            continue
        days.add(parsed.date())
        if parsed.date() == today:
            present_today += 1
        if last_verified is None or parsed > last_verified:
            last_verified = parsed

    streak = 0
    if days:
        cursor = today if today in days else today.fromordinal(today.toordinal() - 1)
        while cursor in days:
            streak += 1
            cursor = cursor.fromordinal(cursor.toordinal() - 1)

    last_text = last_verified.strftime("%d %b, %I:%M %p UTC") if last_verified else None
    return present_today, streak, last_text


def student_dashboard():
    student_data = st.session_state.student_data
    student_id = student_data["student_id"]
    render_hud()

    with st.container(border=True):
        c1, c2 = st.columns([2, 1], vertical_alignment="center", gap="large")
        with c1:
            header_dashboard()
        with c2:
            st.subheader(f"Welcome, {student_data['name']}")
            st.caption("Your academic dashboard is ready.")
            if st.button("Logout", type="secondary", key="student_logout_btn", width="stretch"):
                logout()
                st.rerun()

    loading_placeholder = st.empty()
    with loading_placeholder.container():
        render_subject_skeletons()

    try:
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)
    except DatabaseError:
        loading_placeholder.empty()
        st.error("Could not load your dashboard data. Please refresh the page and try again.")
        return

    loading_placeholder.empty()
    fill_sidebar_stats(*_student_sidebar_stats(logs))

    total_subjects = len(subjects)
    total_classes = len(logs)
    attended_classes = sum(1 for log in logs if log.get("is_present"))
    attendance_rate = round((attended_classes / total_classes) * 100) if total_classes else 0
    total_sessions = len({(log.get("subject_id"), str(log.get("recorded_at"))) for log in logs})

    metric_cols = st.columns(3)
    metric_cols[0].metric("Subjects", total_subjects)
    metric_cols[1].metric("Sessions", total_sessions)
    metric_cols[2].metric("Attendance", f"{attendance_rate}%")

    if total_classes and attendance_rate < 75:
        st.warning(f"Your overall attendance is {attendance_rate}%. Try not to miss upcoming classes.")

    stats_map = {}
    for log in logs:
        sid = log.get("subject_id")
        stats_map.setdefault(sid, {"total": 0, "attended": 0})
        stats_map[sid]["total"] += 1
        if log.get("is_present"):
            stats_map[sid]["attended"] += 1

    if subjects:
        chart_rows = []
        for node in subjects:
            sub = node["subjects"]
            stats = stats_map.get(sub["subject_id"], {"total": 0, "attended": 0})
            rate = round((stats["attended"] / stats["total"]) * 100, 1) if stats["total"] else 0.0
            chart_rows.append({"Subject": sub["name"], "Attendance %": rate})
        with st.container(border=True):
            st.subheader("Attendance analytics")
            st.caption("Attendance percentage for each enrolled subject.")
            st.bar_chart(pd.DataFrame(chart_rows).set_index("Subject"), height=260)

    st.markdown("<div style='height: 0.35rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        c1, c2 = st.columns([2, 1], vertical_alignment="center")
        with c1:
            st.header("Your Enrolled Subjects")
        with c2:
            if st.button("Enroll in Subject", type="primary", width="stretch", key="open_enroll_dialog"):
                enroll_dialog()

    if not subjects:
        empty_state(
            "No subjects yet",
            "Ask your teacher for the subject code, then use Enroll in Subject to join.",
            icon="📚",
        )
    else:
        cols = st.columns(2)
        for i, sub_node in enumerate(subjects):
            sub = sub_node["subjects"]
            sid = sub["subject_id"]
            stats = stats_map.get(sid, {"total": 0, "attended": 0})

            def unenroll_button(student_id=student_id, sid=sid, sub=sub):
                if st.button(
                    "Unenroll from this course",
                    type="tertiary",
                    width="stretch",
                    key=f"unenroll_{sid}",
                ):
                    try:
                        unenroll_student_to_subject(student_id, sid)
                    except DatabaseError:
                        st.error("Could not unenroll. Please try again.")
                        return
                    st.toast(f"Unenrolled from {sub['name']} successfully!")
                    st.rerun()

            with cols[i % 2]:
                subject_card(
                    name=sub["name"],
                    code=sub["subject_code"],
                    section=sub.get("section"),
                    stats=[
                        ("📅", "Total", stats["total"]),
                        ("✅", "Attended", stats["attended"]),
                    ],
                    footer_callback=unenroll_button,
                )

    with st.expander("Profile and privacy"):
        st.write(f"**Name:** {student_data['name']}")
        st.write(f"**Face profile:** {'Enrolled' if student_data.get('face_embedding') else 'Not enrolled'}")
        st.write(f"**Voice profile:** {'Enrolled' if student_data.get('voice_embedding') else 'Not enrolled'}")
        st.caption(
            "Your face and voice embeddings are used only to sign in and mark attendance. "
            "You can remove them at any time."
        )
        col_a, col_b = st.columns(2)
        with col_a:
            if student_data.get("voice_embedding") and st.button(
                "Remove voice profile", key="remove_voice_profile", width="stretch"
            ):
                try:
                    clear_student_voice_embedding(student_id)
                except DatabaseError:
                    st.error("Could not remove your voice profile. Please try again.")
                else:
                    st.session_state.student_data["voice_embedding"] = None
                    st.toast("Voice profile removed")
                    st.rerun()
        with col_b:
            confirm = st.checkbox(
                "I understand this permanently deletes my profile, attendance links and biometric data.",
                key="confirm_delete_profile",
            )
            if st.button(
                "Delete my profile",
                key="delete_profile",
                type="secondary",
                width="stretch",
                disabled=not confirm,
            ):
                try:
                    delete_student(student_id)
                except DatabaseError:
                    st.error("Could not delete your profile. Please try again.")
                else:
                    logout()
                    st.toast("Profile and biometric data deleted")
                    st.rerun()

    footer_dashboard()


def student_screen():
    style_background_dashboard()
    style_base_layout()
    render_sidebar(active_portal="student")

    if "student_data" in st.session_state:
        student_dashboard()
        return

    with st.container(border=True):
        c1, c2 = st.columns([2, 1], vertical_alignment="center", gap="large")
        with c1:
            header_dashboard()
        with c2:
            if st.button("Go back to Home", type="secondary", key="student_back_home", width="stretch"):
                st.session_state["login_type"] = None
                st.rerun()

    render_hud(camera_active=False)
    st.header("Login using FaceID", text_alignment="center")
    st.caption(
        "Allow camera access in your browser when asked. Look straight at the camera "
        "in good lighting. If your face is new, you can register a profile below."
    )
    render_stepper(active=0)

    show_registration = False
    photo_source = st.camera_input("Position your face in the center", key="student_face_cam")

    if photo_source:
        img = None
        try:
            img = np.array(Image.open(photo_source).convert("RGB"))
        except Exception:
            st.error("Could not read the captured image. Please try again.")

        face_confidence = 0.0
        if img is not None:
            with st.spinner("AI is scanning your face..."):
                # Heavy ML libraries (dlib, scikit-learn) load only when needed.
                from src.pipelines.face_pipeline import predict_attendance_scored

                detected, all_ids, num_faces = predict_attendance_scored(img)

            if num_faces == 0:
                st.warning(
                    "No face found. Move closer, improve the lighting, and keep your face centered."
                )
            elif num_faces > 1:
                st.warning("Multiple faces found. Make sure only you are in the camera frame.")
            elif detected:
                student_id = list(detected.keys())[0]
                face_confidence = float(detected.get(student_id, 0.0))
                if show_confidence_scores():
                    confidence_ring("Face Match Confidence", face_confidence)
                try:
                    student = get_student_by_id(student_id)
                except DatabaseError:
                    student = None

                if student:
                    st.session_state.is_logged_in = True
                    st.session_state.user_role = "student"
                    st.session_state.student_data = student
                    st.toast(f"Welcome back {student['name']}")
                    st.rerun()
                else:
                    st.error("Your face matched a profile that no longer exists. Please try again.")
            else:
                st.info("Face not recognized. You might be a new student. Register below to continue.")
                show_registration = True

    if show_registration:
        with st.container(border=True):
            st.header("Register new profile")
            st.caption("A face embedding is required. Voice enrollment is optional.")
            new_name = st.text_input(
                "Enter your name", placeholder="E.g. Nancy Kumari", max_chars=100, key="register_name"
            )

            st.subheader("Voice enrollment (optional)")
            st.info("Record a short phrase to also allow voice-based attendance.")
            audio_data = None
            try:
                audio_data = st.audio_input(
                    "Record a short phrase, for example: 'I am present. My name is Nancy Kumari.'",
                    key="register_voice",
                )
            except Exception:
                st.caption("Voice recording is not available in this browser.")

            consent = st.checkbox(
                "I agree to store my face embedding and, if recorded, my voice embedding "
                "for attendance verification.",
                key="register_consent",
            )

            if st.button("Create Account", type="primary", key="create_account", width="stretch"):
                clean_name = (new_name or "").strip()
                if not consent:
                    st.warning("Please give consent to store your biometric data before creating an account.")
                elif len(clean_name) < 2:
                    st.warning("Please enter your full name (at least 2 characters).")
                else:
                    with st.spinner("Creating your profile..."):
                        from src.pipelines.face_pipeline import get_face_embeddings

                        try:
                            img = np.array(Image.open(photo_source).convert("RGB"))
                            encodings = get_face_embeddings(img)
                        except Exception:
                            encodings = []

                        if not encodings:
                            st.error(
                                "Could not capture your facial features. Retake the photo in better lighting."
                            )
                        else:
                            face_emb = encodings[0].tolist()
                            voice_emb = None
                            if audio_data is not None:
                                from src.pipelines.voice_pipeline import get_voice_embedding

                                voice_emb = get_voice_embedding(audio_data.getvalue())
                                if voice_emb is None:
                                    st.warning(
                                        "Your voice sample could not be used. The profile will be "
                                        "created with face data only."
                                    )

                            try:
                                response_data = create_student(
                                    clean_name, face_embedding=face_emb, voice_embedding=voice_emb
                                )
                            except (DatabaseError, ValueError) as exc:
                                st.error(str(exc))
                            else:
                                if response_data:
                                    from src.pipelines.face_pipeline import train_classifier

                                    train_classifier()
                                    st.session_state.is_logged_in = True
                                    st.session_state.user_role = "student"
                                    st.session_state.student_data = response_data[0]
                                    st.toast(f"Profile created! Hi {clean_name}!")
                                    st.rerun()

    footer_dashboard()
