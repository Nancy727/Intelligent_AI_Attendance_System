import pandas as pd
import streamlit as st

from src.components.dialog_attendance_results import show_attendance_result
from src.components.stepper import render_stepper
from src.components.waveform import render_waveform
from src.database.db import DatabaseError, get_enrolled_students, utc_now_iso


@st.dialog("Voice Attendance")
def voice_attendance_dialog(selected_subject_id, subject_name=None):
    st.write("Record the class saying 'I am present'. The AI will match voices to enrolled students.")
    st.caption(
        "Allow microphone access in your browser when asked. Use a quiet room and ask "
        "students to speak clearly, one at a time."
    )

    if st.session_state.get("voice_attendance_subject") != selected_subject_id:
        st.session_state.pop("voice_attendance_results", None)
        st.session_state["voice_attendance_subject"] = selected_subject_id

    render_stepper(active=1)
    audio_data = st.audio_input("Record classroom audio", key="voice_attendance_audio")
    render_waveform(active=audio_data is not None)
    if audio_data is None:
        st.caption("The waveform starts moving when a recording is ready to analyze.")

    if st.button(
        "Analyze Audio",
        width="stretch",
        type="primary",
        key="voice_analyze",
        disabled=audio_data is None,
    ):
        with st.spinner("Processing audio..."):
            try:
                enrolled_students = get_enrolled_students(selected_subject_id)
            except DatabaseError:
                st.error("Could not load enrolled students. Please try again.")
                return

            if not enrolled_students:
                st.warning("No students are enrolled in this subject.")
                return

            candidates_dict = {
                int(node["students"]["student_id"]): node["students"].get("voice_embedding")
                for node in enrolled_students
                if node["students"].get("voice_embedding")
            }
            if not candidates_dict:
                st.error(
                    "No enrolled students have a voice profile. Ask students to enroll "
                    "with a voice sample."
                )
                return

            # Heavy ML libraries (librosa, torch) load only when needed.
            from src.pipelines.voice_pipeline import process_bulk_audio

            detected_scores = process_bulk_audio(audio_data.getvalue(), candidates_dict)
            if not detected_scores:
                st.warning(
                    "No enrolled voice was recognized. Check the recording volume, "
                    "reduce background noise, and try again."
                )

            results, attendance_to_log = [], []
            current_timestamp = utc_now_iso()

            for node in enrolled_students:
                student = node["students"]
                score = float(detected_scores.get(int(student["student_id"]), 0.0))
                is_present = score > 0

                results.append(
                    {
                        "Name": student["name"],
                        "ID": student["student_id"],
                        "Match Score": f"{score:.2f}" if is_present else "-",
                        "Status": "✅ Present" if is_present else "❌ Absent",
                    }
                )
                attendance_to_log.append(
                    {
                        "student_id": student["student_id"],
                        "subject_id": selected_subject_id,
                        "recorded_at": current_timestamp,
                        "is_present": bool(is_present),
                    }
                )

            st.session_state["voice_attendance_results"] = (
                pd.DataFrame(results),
                attendance_to_log,
            )

    stored = st.session_state.get("voice_attendance_results")
    if stored and st.session_state.get("voice_attendance_subject") == selected_subject_id:
        st.divider()
        df_results, logs = stored
        show_attendance_result(df_results, logs, subject_name)
