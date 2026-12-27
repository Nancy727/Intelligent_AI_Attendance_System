import pytest

import src.database.db as db
from tests.fakes import FakeSupabase


@pytest.fixture
def fake_supabase(monkeypatch):
    fake = FakeSupabase()
    monkeypatch.setattr(db, "supabase", fake)
    return fake


def _student_row(student_id, name="Student", face=None, voice=None):
    return {
        "student_id": student_id,
        "name": name,
        "face_embedding": face,
        "voice_embedding": voice,
    }


# ---------------------------------------------------------------------------
# Passwords and teachers
# ---------------------------------------------------------------------------

def test_password_hashing_round_trip():
    hashed = db.hash_pass("secret-pass")
    assert hashed != "secret-pass"
    assert db.check_pass("secret-pass", hashed)
    assert not db.check_pass("wrong-pass", hashed)
    assert not db.check_pass("anything", "not-a-bcrypt-hash")


def test_create_teacher_hashes_password(fake_supabase):
    created = db.create_teacher("teacher1", "StrongPass1", "Teacher One")
    assert created[0]["username"] == "teacher1"
    stored = fake_supabase.tables["teachers"][0]
    assert stored["password"] != "StrongPass1"
    assert db.check_pass("StrongPass1", stored["password"])


def test_create_teacher_rejects_duplicate_username(fake_supabase):
    db.create_teacher("teacher1", "StrongPass1", "Teacher One")
    with pytest.raises(db.DuplicateError):
        db.create_teacher("teacher1", "OtherPass1", "Someone Else")


def test_teacher_login_success_and_failure(fake_supabase):
    db.create_teacher("teacher1", "StrongPass1", "Teacher One")
    assert db.teacher_login("teacher1", "StrongPass1")["username"] == "teacher1"
    assert db.teacher_login("teacher1", "wrong") is None
    assert db.teacher_login("missing", "StrongPass1") is None
    assert db.teacher_login("", "") is None


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

def test_create_student_validates_inputs(fake_supabase):
    with pytest.raises(ValueError):
        db.create_student("A", face_embedding=[0.0] * 128)
    with pytest.raises(ValueError):
        db.create_student("Valid Name", face_embedding=[0.0] * 127)
    with pytest.raises(ValueError):
        db.create_student("Valid Name", face_embedding=[0.0] * 128, voice_embedding=[0.0] * 10)

    created = db.create_student("Valid Name", face_embedding=[0.1] * 128, voice_embedding=[0.2] * 256)
    assert created[0]["name"] == "Valid Name"
    assert len(created[0]["face_embedding"]) == 128
    assert len(created[0]["voice_embedding"]) == 256


def test_clear_student_voice_embedding(fake_supabase):
    db.create_student("Voice Student", face_embedding=[0.1] * 128, voice_embedding=[0.2] * 256)
    student_id = fake_supabase.tables["students"][0]["student_id"]
    db.clear_student_voice_embedding(student_id)
    assert fake_supabase.tables["students"][0]["voice_embedding"] is None
    assert fake_supabase.tables["students"][0]["face_embedding"] == [0.1] * 128


def test_delete_student(fake_supabase):
    db.create_student("Temp Student", face_embedding=[0.1] * 128)
    student_id = fake_supabase.tables["students"][0]["student_id"]
    db.delete_student(student_id)
    assert fake_supabase.tables["students"] == []


# ---------------------------------------------------------------------------
# Subjects and enrollment
# ---------------------------------------------------------------------------

def test_create_subject_normalizes_code_and_blocks_duplicates(fake_supabase):
    created = db.create_subject(" cs101 ", "Computer Science", "A", 1)
    assert created[0]["subject_code"] == "CS101"
    with pytest.raises(db.DuplicateError):
        db.create_subject("cs101", "Another Name", "B", 1)


def test_get_teacher_subjects_computes_counts(fake_supabase):
    fake_supabase.tables["subjects"] = [
        {
            "subject_id": 10,
            "name": "Maths",
            "subject_code": "MATH1",
            "section": "A",
            "teacher_id": 1,
            "subject_students": [
                {"id": 1, "student_id": 1, "subject_id": 10, "students": {"name": "Asha"}},
                {"id": 2, "student_id": 2, "subject_id": 10, "students": {"name": "Ben"}},
            ],
            "attendance_logs": [
                {"recorded_at": "2026-01-01T10:00:00+00:00"},
                {"recorded_at": "2026-01-01T10:00:00+00:00"},
                {"recorded_at": "2026-01-02T10:00:00+00:00"},
            ],
        }
    ]
    subjects = db.get_teacher_subjects(1)
    assert subjects[0]["total_students"] == 2
    assert subjects[0]["total_classes"] == 2
    assert subjects[0]["student_names"] == ["Asha", "Ben"]
    assert "subject_students" not in subjects[0]


def test_enroll_is_idempotent(fake_supabase):
    first = db.enroll_student_to_subject(1, 10)
    second = db.enroll_student_to_subject(1, 10)
    assert len(first) == 1
    assert len(second) == 1
    assert len(fake_supabase.tables["subject_students"]) == 1


def test_unenroll_removes_only_matching_row(fake_supabase):
    db.enroll_student_to_subject(1, 10)
    db.enroll_student_to_subject(2, 10)
    db.unenroll_student_to_subject(1, 10)
    remaining = fake_supabase.tables["subject_students"]
    assert len(remaining) == 1
    assert remaining[0]["student_id"] == 2


def test_get_student_subjects_skips_nodes_without_subject(fake_supabase):
    fake_supabase.tables["subject_students"] = [
        {"student_id": 1, "subject_id": 10, "subjects": {"subject_id": 10, "name": "Maths"}},
        {"student_id": 1, "subject_id": 11, "subjects": None},
    ]
    subjects = db.get_student_subjects(1)
    assert len(subjects) == 1


# ---------------------------------------------------------------------------
# Attendance and duplicate prevention
# ---------------------------------------------------------------------------

def test_create_attendance_inserts_rows(fake_supabase):
    logs = [
        {"student_id": 1, "subject_id": 10, "recorded_at": "2026-01-01T10:00:00", "is_present": True},
        {"student_id": 2, "subject_id": 10, "recorded_at": "2026-01-01T10:00:00", "is_present": False},
    ]
    saved = db.create_attendance(logs)
    assert len(saved) == 2
    assert all(row["recorded_at"] == "2026-01-01T10:00:00+00:00" for row in saved)


def test_create_attendance_deduplicates_within_batch(fake_supabase):
    row = {"student_id": 1, "subject_id": 10, "recorded_at": "2026-01-01T10:00:00", "is_present": True}
    saved = db.create_attendance([row, dict(row)])
    assert len(saved) == 1
    assert len(fake_supabase.tables["attendance_logs"]) == 1


def test_create_attendance_skips_existing_session(fake_supabase):
    timestamp = "2026-01-01T10:00:00"
    logs = [
        {"student_id": 1, "subject_id": 10, "recorded_at": timestamp, "is_present": True},
        {"student_id": 2, "subject_id": 10, "recorded_at": timestamp, "is_present": True},
    ]
    assert len(db.create_attendance(logs)) == 2

    # Retry with a different timestamp format for the same session.
    retry = [
        {"student_id": 1, "subject_id": 10, "recorded_at": "2026-01-01T10:00:00+00:00", "is_present": True},
        {"student_id": 2, "subject_id": 10, "recorded_at": "2026-01-01T10:00:00Z", "is_present": False},
    ]
    assert db.create_attendance(retry) == []
    assert len(fake_supabase.tables["attendance_logs"]) == 2

    # A new session at a different time inserts normally.
    later = [{"student_id": 1, "subject_id": 10, "recorded_at": "2026-01-02T10:00:00", "is_present": False}]
    assert len(db.create_attendance(later)) == 1
    assert len(fake_supabase.tables["attendance_logs"]) == 3


def test_create_attendance_validates_rows(fake_supabase):
    with pytest.raises(ValueError):
        db.create_attendance([{"student_id": 1}])
    assert db.create_attendance([]) == []


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

def test_database_errors_are_wrapped(fake_supabase):
    fake_supabase.fail_tables.add("students")
    with pytest.raises(db.DatabaseError):
        db.get_all_students()

    fake_supabase.fail_tables.add("attendance_logs")
    with pytest.raises(db.DatabaseError):
        db.create_attendance(
            [{"student_id": 1, "subject_id": 10, "recorded_at": "2026-01-01T10:00:00", "is_present": True}]
        )


def test_timestamp_canonicalization():
    assert db._canonical_iso("2026-01-01T10:00:00") == "2026-01-01T10:00:00+00:00"
    assert db._canonical_iso("2026-01-01T10:00:00Z") == "2026-01-01T10:00:00+00:00"
    assert db._canonical_iso("2026-01-01T12:00:00+02:00") == "2026-01-01T10:00:00+00:00"
    assert db._canonical_iso("garbage") == ""
    assert db._canonical_iso(None) == ""
