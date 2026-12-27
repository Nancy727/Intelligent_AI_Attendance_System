"""Supabase data-access layer for GazeHum.

Rules used in this module:
- Unexpected database failures raise ``DatabaseError`` with a friendly message.
  The real error is logged, never shown to the user.
- Uniqueness conflicts raise ``DuplicateError`` (a ``ValueError``) so the UI can
  show a clear validation message.
- Attendance writes are idempotent: an existing
  (student_id, subject_id, recorded_at) row is never inserted twice.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import bcrypt

from src.database.config import supabase

logger = logging.getLogger(__name__)

FACE_EMBEDDING_SIZE = 128
VOICE_EMBEDDING_SIZE = 256


class DatabaseError(RuntimeError):
    """Raised when a Supabase operation fails."""


class DuplicateError(ValueError):
    """Raised when a record with the same unique key already exists."""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def utc_now_iso() -> str:
    """Return the current UTC time as a second-precision ISO-8601 string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _canonical_iso(value: Any) -> str:
    """Normalize a timestamp string to a UTC ISO-8601 string.

    Naive timestamps are treated as UTC, matching Supabase ``timestamptz``.
    Returns an empty string when the value cannot be parsed.
    """
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _execute(description: str, query):
    try:
        return query.execute()
    except Exception as exc:  # supabase/postgrest raises several error types
        logger.exception("Supabase operation failed: %s", description)
        raise DatabaseError("The database request failed. Please try again.") from exc


def _is_duplicate_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return "duplicate" in text or "23505" in text


def _validate_embedding(values, expected_size: int, label: str):
    if values is None:
        return None
    try:
        vector = [float(v) for v in values]
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} is not a valid numeric vector.") from exc
    if len(vector) != expected_size:
        raise ValueError(f"{label} must contain {expected_size} values.")
    return vector


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------

def hash_pass(pwd: str) -> str:
    return bcrypt.hashpw(str(pwd).encode(), bcrypt.gensalt()).decode()


def check_pass(pwd: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(str(pwd).encode(), str(hashed).encode())
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# Teachers
# ---------------------------------------------------------------------------

def check_teacher_exists(username: str) -> bool:
    username = (username or "").strip()
    if not username:
        return False
    response = _execute(
        "check teacher exists",
        supabase.table("teachers").select("username").eq("username", username),
    )
    return len(response.data) > 0


def create_teacher(username: str, password: str, name: str):
    username = (username or "").strip()
    name = (name or "").strip()
    if not username or not password or not name:
        raise ValueError("Username, password and name are required.")
    if check_teacher_exists(username):
        raise DuplicateError("Username already taken")

    data = {"username": username, "password": hash_pass(password), "name": name}
    try:
        response = supabase.table("teachers").insert(data).execute()
    except Exception as exc:
        if _is_duplicate_error(exc):
            raise DuplicateError("Username already taken") from exc
        logger.exception("Supabase operation failed: create teacher")
        raise DatabaseError("Could not create the teacher account. Please try again.") from exc
    return response.data


def teacher_login(username: str, password: str):
    username = (username or "").strip()
    if not username or not password:
        return None
    response = _execute(
        "teacher login",
        supabase.table("teachers").select("*").eq("username", username),
    )
    if response.data:
        teacher = response.data[0]
        if check_pass(password, teacher.get("password", "")):
            return teacher
    return None


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

def get_all_students():
    response = _execute(
        "get all students",
        supabase.table("students").select("*").order("student_id"),
    )
    return response.data


def get_student_by_id(student_id: int):
    response = _execute(
        "get student by id",
        supabase.table("students").select("*").eq("student_id", int(student_id)).limit(1),
    )
    return response.data[0] if response.data else None


def create_student(new_name: str, face_embedding=None, voice_embedding=None):
    new_name = (new_name or "").strip()
    if len(new_name) < 2 or len(new_name) > 100:
        raise ValueError("Name must be between 2 and 100 characters.")

    face_embedding = _validate_embedding(face_embedding, FACE_EMBEDDING_SIZE, "Face embedding")
    voice_embedding = _validate_embedding(voice_embedding, VOICE_EMBEDDING_SIZE, "Voice embedding")

    data = {
        "name": new_name,
        "face_embedding": face_embedding,
        "voice_embedding": voice_embedding,
    }
    response = _execute("create student", supabase.table("students").insert(data))
    return response.data


def update_student_biometrics(student_id: int, face_embedding=None, voice_embedding=None):
    """Update stored biometric vectors. Pass ``None`` to clear a vector."""
    updates = {}
    if face_embedding is not None:
        updates["face_embedding"] = _validate_embedding(
            face_embedding, FACE_EMBEDDING_SIZE, "Face embedding"
        )
    if voice_embedding is not None:
        updates["voice_embedding"] = _validate_embedding(
            voice_embedding, VOICE_EMBEDDING_SIZE, "Voice embedding"
        )
    if not updates:
        return []

    response = _execute(
        "update student biometrics",
        supabase.table("students").update(updates).eq("student_id", int(student_id)),
    )
    return response.data


def clear_student_voice_embedding(student_id: int):
    response = _execute(
        "clear student voice embedding",
        supabase.table("students")
        .update({"voice_embedding": None})
        .eq("student_id", int(student_id)),
    )
    return response.data


def clear_student_biometrics(student_id: int):
    response = _execute(
        "clear student biometrics",
        supabase.table("students")
        .update({"face_embedding": None, "voice_embedding": None})
        .eq("student_id", int(student_id)),
    )
    return response.data


def delete_student(student_id: int):
    """Delete a student profile. Related enrollments and attendance cascade."""
    response = _execute(
        "delete student",
        supabase.table("students").delete().eq("student_id", int(student_id)),
    )
    return response.data


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------

def get_subject_by_code(subject_code: str):
    subject_code = (subject_code or "").strip()
    if not subject_code:
        return None
    response = _execute(
        "get subject by code",
        supabase.table("subjects")
        .select("subject_id, name, subject_code, section")
        .ilike("subject_code", subject_code)
        .limit(1),
    )
    return response.data[0] if response.data else None


def create_subject(subject_code: str, name: str, section: str, teacher_id: int):
    subject_code = (subject_code or "").strip().upper()
    name = (name or "").strip()
    section = (section or "").strip()

    if not subject_code or not name or not section:
        raise ValueError("Subject code, name and section are required.")
    if get_subject_by_code(subject_code):
        raise DuplicateError("A subject with this code already exists.")

    data = {
        "subject_code": subject_code,
        "name": name,
        "section": section,
        "teacher_id": int(teacher_id),
    }
    try:
        response = supabase.table("subjects").insert(data).execute()
    except Exception as exc:
        if _is_duplicate_error(exc):
            raise DuplicateError("A subject with this code already exists.") from exc
        logger.exception("Supabase operation failed: create subject")
        raise DatabaseError("Could not create the subject. Please try again.") from exc
    return response.data


def get_teacher_subjects(teacher_id: int):
    response = _execute(
        "get teacher subjects",
        supabase.table("subjects")
        .select("*, subject_students(*, students(name)), attendance_logs(recorded_at)")
        .eq("teacher_id", int(teacher_id))
        .order("created_at", desc=True),
    )
    subjects = response.data or []

    for sub in subjects:
        enrolled = sub.get("subject_students") or []
        sub["total_students"] = len(enrolled)
        sub["student_names"] = [
            node["students"]["name"]
            for node in enrolled
            if node.get("students") and node["students"].get("name")
        ]
        attendance = sub.get("attendance_logs") or []
        unique_sessions = {
            _canonical_iso(log.get("recorded_at")) for log in attendance if log.get("recorded_at")
        }
        sub["total_classes"] = len(unique_sessions)

        sub.pop("subject_students", None)
        sub.pop("attendance_logs", None)

    return subjects


# ---------------------------------------------------------------------------
# Enrollment
# ---------------------------------------------------------------------------

def enroll_student_to_subject(student_id: int, subject_id: int):
    """Enroll a student. Calling it twice returns the existing enrollment."""
    student_id = int(student_id)
    subject_id = int(subject_id)

    existing = _execute(
        "check existing enrollment",
        supabase.table("subject_students")
        .select("*")
        .eq("student_id", student_id)
        .eq("subject_id", subject_id)
        .limit(1),
    )
    if existing.data:
        return existing.data

    data = {"student_id": student_id, "subject_id": subject_id}
    try:
        response = supabase.table("subject_students").insert(data).execute()
    except Exception as exc:
        if _is_duplicate_error(exc):
            return existing.data or [data]
        logger.exception("Supabase operation failed: enroll student")
        raise DatabaseError("Could not enroll in the subject. Please try again.") from exc
    return response.data


def unenroll_student_to_subject(student_id: int, subject_id: int):
    response = _execute(
        "unenroll student",
        supabase.table("subject_students")
        .delete()
        .eq("student_id", int(student_id))
        .eq("subject_id", int(subject_id)),
    )
    return response.data


def get_student_subjects(student_id: int):
    response = _execute(
        "get student subjects",
        supabase.table("subject_students")
        .select("*, subjects(*)")
        .eq("student_id", int(student_id))
        .order("enrolled_at", desc=True),
    )
    return [node for node in (response.data or []) if node.get("subjects")]


def get_enrolled_students(subject_id: int):
    response = _execute(
        "get enrolled students",
        supabase.table("subject_students")
        .select("*, students(*)")
        .eq("subject_id", int(subject_id))
        .order("enrolled_at"),
    )
    return [node for node in (response.data or []) if node.get("students")]


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

def get_student_attendance(student_id: int):
    response = _execute(
        "get student attendance",
        supabase.table("attendance_logs")
        .select("*, subjects(*)")
        .eq("student_id", int(student_id))
        .order("recorded_at", desc=True),
    )
    return response.data or []


def create_attendance(logs):
    """Insert attendance rows, skipping duplicates.

    A row is a duplicate when the same (student_id, subject_id, recorded_at)
    already exists in the database or appears twice in ``logs``.
    Returns only the rows that were actually inserted.
    """
    if not logs:
        return []

    prepared = []
    seen = set()
    for log in logs:
        try:
            student_id = int(log["student_id"])
            subject_id = int(log["subject_id"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Each attendance record needs a student_id and subject_id.") from exc

        recorded_at = _canonical_iso(log.get("recorded_at")) or utc_now_iso()
        key = (student_id, subject_id, recorded_at)
        if key in seen:
            continue
        seen.add(key)
        prepared.append(
            {
                "student_id": student_id,
                "subject_id": subject_id,
                "recorded_at": recorded_at,
                "is_present": bool(log.get("is_present", False)),
            }
        )

    if not prepared:
        return []

    subject_ids = sorted({row["subject_id"] for row in prepared})
    timestamps = sorted({row["recorded_at"] for row in prepared})

    existing = _execute(
        "fetch existing attendance",
        supabase.table("attendance_logs")
        .select("student_id, subject_id, recorded_at")
        .in_("subject_id", subject_ids)
        .in_("recorded_at", timestamps),
    )
    existing_keys = {
        (int(row["student_id"]), int(row["subject_id"]), _canonical_iso(row.get("recorded_at")))
        for row in (existing.data or [])
    }

    new_rows = [
        row
        for row in prepared
        if (row["student_id"], row["subject_id"], row["recorded_at"]) not in existing_keys
    ]
    if not new_rows:
        return []

    try:
        response = supabase.table("attendance_logs").insert(new_rows).execute()
    except Exception as exc:
        if _is_duplicate_error(exc):
            logger.warning("Duplicate attendance insert blocked by database constraint.")
            return []
        logger.exception("Supabase operation failed: create attendance")
        raise DatabaseError("Could not save attendance. Please try again.") from exc
    return response.data


def get_attendance_for_teacher(teacher_id: int):
    response = _execute(
        "get attendance for teacher",
        supabase.table("attendance_logs")
        .select("*, subjects!inner(*), students(name)")
        .eq("subjects.teacher_id", int(teacher_id))
        .order("recorded_at", desc=True),
    )
    return response.data or []
