"""Integration tests against a real Supabase project.

Run with:
    GAZEHUM_INTEGRATION=1 SUPABASE_URL=... SUPABASE_KEY=... pytest tests/test_integration_supabase.py

The test creates its own teacher, student, and subject, then deletes them.
It never reads or modifies unrelated rows. Skipped by default.
"""

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("GAZEHUM_INTEGRATION") != "1",
    reason="Set GAZEHUM_INTEGRATION=1 with real Supabase credentials to run",
)

if os.environ.get("GAZEHUM_INTEGRATION") == "1":
    import src.database.db as db
    from src.database.config import supabase


def test_full_crud_journey_and_duplicate_prevention():
    suffix = uuid.uuid4().hex[:8]
    teacher_id = student_id = subject_id = None

    try:
        # Teacher lifecycle
        username = f"qa_teacher_{suffix}"
        created = db.create_teacher(username, "StrongPass1!", "QA Teacher")
        teacher_id = created[0]["teacher_id"]
        assert db.check_teacher_exists(username)
        with pytest.raises(db.DuplicateError):
            db.create_teacher(username, "StrongPass1!", "Duplicate")
        assert db.teacher_login(username, "StrongPass1!")["teacher_id"] == teacher_id
        assert db.teacher_login(username, "wrong-password") is None

        # Subject lifecycle
        code = f"QA{suffix[:5].upper()}"
        created_subject = db.create_subject(code.lower(), "QA Subject", "A", teacher_id)
        subject_id = created_subject[0]["subject_id"]
        assert created_subject[0]["subject_code"] == code
        with pytest.raises(db.DuplicateError):
            db.create_subject(code, "QA Subject 2", "B", teacher_id)
        assert db.get_subject_by_code(code.lower())["subject_id"] == subject_id

        subjects = db.get_teacher_subjects(teacher_id)
        assert any(sub["subject_id"] == subject_id for sub in subjects)

        # Student lifecycle
        face = [float(i % 7) for i in range(128)]
        created_student = db.create_student(f"QA Student {suffix}", face_embedding=face)
        student_id = created_student[0]["student_id"]
        assert db.get_student_by_id(student_id)["name"] == f"QA Student {suffix}"

        # Enrollment is idempotent
        db.enroll_student_to_subject(student_id, subject_id)
        db.enroll_student_to_subject(student_id, subject_id)
        enrolled = db.get_student_subjects(student_id)
        assert sum(1 for node in enrolled if node["subject_id"] == subject_id) == 1

        subjects = db.get_teacher_subjects(teacher_id)
        subject = next(sub for sub in subjects if sub["subject_id"] == subject_id)
        assert subject["total_students"] == 1
        assert f"QA Student {suffix}" in subject["student_names"]
        assert len(db.get_enrolled_students(subject_id)) == 1

        # Attendance session + duplicate prevention
        timestamp = db.utc_now_iso()
        logs = [
            {
                "student_id": student_id,
                "subject_id": subject_id,
                "recorded_at": timestamp,
                "is_present": True,
            }
        ]
        saved = db.create_attendance(logs)
        assert len(saved) == 1

        # Same session again -> no new rows
        assert db.create_attendance(logs) == []
        naive_retry = [dict(logs[0], recorded_at=timestamp.replace("+00:00", ""))]
        assert db.create_attendance(naive_retry) == []

        history = db.get_student_attendance(student_id)
        assert len(history) == 1
        assert history[0]["is_present"] is True

        teacher_records = db.get_attendance_for_teacher(teacher_id)
        matching = [r for r in teacher_records if r["subject_id"] == subject_id]
        assert len(matching) == 1
        assert matching[0]["students"]["name"] == f"QA Student {suffix}"

        subject = next(
            sub for sub in db.get_teacher_subjects(teacher_id) if sub["subject_id"] == subject_id
        )
        assert subject["total_classes"] == 1

        # Biometric data removal
        db.clear_student_voice_embedding(student_id)
        assert db.get_student_by_id(student_id)["face_embedding"] is not None

        # Unenroll and delete student (cascades enrollment + attendance)
        db.unenroll_student_to_subject(student_id, subject_id)
        assert db.get_student_subjects(student_id) == []
        db.delete_student(student_id)
        student_id = None

        # Subject cleanup check happens in finally
        assert db.get_attendance_for_teacher(teacher_id) == []
    finally:
        # Best-effort cleanup of only the rows created by this test.
        if subject_id is not None:
            try:
                supabase.table("attendance_logs").delete().eq("subject_id", subject_id).execute()
                supabase.table("subject_students").delete().eq("subject_id", subject_id).execute()
                supabase.table("subjects").delete().eq("subject_id", subject_id).execute()
            except Exception:
                pass
        if student_id is not None:
            try:
                supabase.table("students").delete().eq("student_id", student_id).execute()
            except Exception:
                pass
        if teacher_id is not None:
            try:
                supabase.table("teachers").delete().eq("teacher_id", teacher_id).execute()
            except Exception:
                pass
