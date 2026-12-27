"""Face detection, embedding, and identification pipeline.

Model stack (unchanged from the original project):
- dlib HOG frontal face detector
- dlib 68-point shape predictor (face_recognition_models)
- dlib ResNet face recognition model -> 128-D embedding
- scikit-learn Linear SVM over stored student embeddings
- Euclidean distance verification with a 0.6 threshold
"""

from __future__ import annotations

import logging
import time

import dlib
import face_recognition_models
import numpy as np
import streamlit as st
from sklearn.svm import SVC

from src.database.db import DatabaseError, get_all_students

logger = logging.getLogger(__name__)

EMBEDDING_SIZE = 128
RESEMBLANCE_THRESHOLD = 0.6
MIN_IMAGE_SIDE = 40


@st.cache_resource
def load_dlib_models():
    """Load dlib models once per process."""
    try:
        detector = dlib.get_frontal_face_detector()
        sp = dlib.shape_predictor(face_recognition_models.pose_predictor_model_location())
        facerec = dlib.face_recognition_model_v1(
            face_recognition_models.face_recognition_model_location()
        )
    except Exception as exc:
        logger.exception("Could not load dlib face models")
        raise RuntimeError("Face recognition models could not be loaded.") from exc
    return detector, sp, facerec


def _to_rgb_array(image_np):
    """Convert any image array to a contiguous uint8 RGB array, or None."""
    if image_np is None:
        return None
    array = np.asarray(image_np)
    if array.size == 0 or array.ndim not in (2, 3):
        return None

    if array.ndim == 2:
        array = np.stack([array, array, array], axis=-1)
    elif array.shape[2] == 4:
        array = array[:, :, :3]
    elif array.shape[2] == 1:
        array = np.repeat(array, 3, axis=2)

    if array.shape[0] < MIN_IMAGE_SIDE or array.shape[1] < MIN_IMAGE_SIDE:
        return None

    if array.dtype != np.uint8:
        if array.dtype.kind == "f" and float(np.nanmax(array)) <= 1.0:
            array = array * 255.0
        array = np.clip(array, 0, 255).astype(np.uint8)

    return np.ascontiguousarray(array[:, :, :3])


def get_face_embeddings(image_np):
    """Return a list of 128-D embeddings, one per detected face."""
    rgb = _to_rgb_array(image_np)
    if rgb is None:
        return []

    detector, sp, facerec = load_dlib_models()
    faces = detector(rgb, 1)

    encodings = []
    for face in faces:
        try:
            shape = sp(rgb, face)
            face_descriptor = facerec.compute_face_descriptor(rgb, shape, 1)
            encoding = np.asarray(face_descriptor, dtype=np.float64).ravel()
            if encoding.shape == (EMBEDDING_SIZE,) and np.all(np.isfinite(encoding)):
                encodings.append(encoding)
        except Exception:
            logger.exception("Skipped a face that could not be encoded")
    return encodings


@st.cache_resource
def get_trained_model():
    """Build the identity classifier from the stored student embeddings.

    The result is cached per process. Call ``train_classifier()`` after any
    enrollment change to refresh it.
    """
    try:
        student_db = get_all_students()
    except DatabaseError:
        logger.exception("Could not load students for the face model")
        return None

    X, y = [], []
    for student in student_db or []:
        embedding = student.get("face_embedding")
        if not embedding:
            continue
        try:
            vector = np.asarray(embedding, dtype=np.float64).ravel()
        except (TypeError, ValueError):
            continue
        if vector.shape != (EMBEDDING_SIZE,) or not np.all(np.isfinite(vector)):
            logger.warning("Skipped student %s with an invalid face embedding", student.get("student_id"))
            continue
        X.append(vector)
        y.append(int(student["student_id"]))

    if not X:
        return None

    classes = sorted(set(y))
    embeddings_by_class = {cid: [] for cid in classes}
    for vector, label in zip(X, y):
        embeddings_by_class[label].append(vector)

    clf = None
    if len(classes) >= 2:
        clf = SVC(kernel="linear", class_weight="balanced")
        try:
            clf.fit(np.vstack(X), y)
        except ValueError:
            logger.exception("SVM training failed; falling back to distance matching")
            clf = None

    return {
        "clf": clf,
        "X": X,
        "y": y,
        "classes": classes,
        "embeddings_by_class": embeddings_by_class,
    }


def train_classifier():
    """Clear only the trained face model cache and rebuild it."""
    get_trained_model.clear()
    model_data = get_trained_model()
    return bool(model_data)


def _match_face(encoding, model_data, threshold: float = RESEMBLANCE_THRESHOLD):
    """Return (student_id or None, distance or None) for one embedding."""
    vector = np.asarray(encoding, dtype=np.float64).ravel()
    if vector.shape != (EMBEDDING_SIZE,) or not np.all(np.isfinite(vector)):
        return None, None

    classes = model_data["classes"]
    clf = model_data.get("clf")
    if clf is not None:
        try:
            predicted_id = int(clf.predict([vector])[0])
        except Exception:
            logger.exception("SVM prediction failed")
            return None, None
    else:
        predicted_id = classes[0]

    candidates = model_data["embeddings_by_class"].get(predicted_id, [])
    if not candidates:
        return None, None

    best_distance = min(float(np.linalg.norm(candidate - vector)) for candidate in candidates)
    if best_distance <= threshold:
        return predicted_id, best_distance
    return None, best_distance


def predict_attendance(class_image_np):
    """Detect faces and match them to enrolled students.

    Returns ``(detected_student_dict, all_student_ids, num_faces_detected)``.
    ``detected_student_dict`` maps matched student_id -> True.
    """
    started = time.perf_counter()
    encodings = get_face_embeddings(class_image_np)
    detected_student = {}

    model_data = get_trained_model()
    if not model_data or not encodings:
        logger.info(
            "Face inference: %d face(s), 0 matched, %.2fs",
            len(encodings),
            time.perf_counter() - started,
        )
        return detected_student, [], len(encodings)

    all_students = list(model_data["classes"])
    for encoding in encodings:
        student_id, _distance = _match_face(encoding, model_data)
        if student_id is not None:
            detected_student[student_id] = True

    logger.info(
        "Face inference: %d face(s), %d matched, %.2fs",
        len(encodings),
        len(detected_student),
        time.perf_counter() - started,
    )
    return detected_student, all_students, len(encodings)


def predict_attendance_scored(class_image_np):
    """Same matching as ``predict_attendance``, with a confidence score per match.

    Returns ``(detected_scores, all_student_ids, num_faces_detected)`` where
    ``detected_scores`` maps matched student_id -> confidence percent based on
    the real embedding distance (0.0 at the match threshold, 100.0 at distance 0).
    """
    started = time.perf_counter()
    encodings = get_face_embeddings(class_image_np)
    detected_scores = {}

    model_data = get_trained_model()
    if not model_data or not encodings:
        logger.info(
            "Face inference: %d face(s), 0 matched, %.2fs",
            len(encodings),
            time.perf_counter() - started,
        )
        return detected_scores, [], len(encodings)

    all_students = list(model_data["classes"])
    for encoding in encodings:
        student_id, distance = _match_face(encoding, model_data)
        if student_id is not None and distance is not None:
            confidence = max(0.0, 1.0 - (float(distance) / RESEMBLANCE_THRESHOLD)) * 100.0
            detected_scores[student_id] = max(
                confidence, detected_scores.get(student_id, 0.0)
            )

    logger.info(
        "Face inference: %d face(s), %d matched, %.2fs",
        len(encodings),
        len(detected_scores),
        time.perf_counter() - started,
    )
    return detected_scores, all_students, len(encodings)
