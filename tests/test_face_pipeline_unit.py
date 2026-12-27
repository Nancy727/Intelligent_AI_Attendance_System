import numpy as np
import pytest

import src.pipelines.face_pipeline as fp


def _unit_vector(index, size=128):
    vector = np.zeros(size, dtype=np.float64)
    vector[index] = 1.0
    return vector


@pytest.fixture
def two_student_model(monkeypatch):
    students = [
        {"student_id": 1, "face_embedding": _unit_vector(0).tolist()},
        {"student_id": 2, "face_embedding": _unit_vector(1).tolist()},
    ]
    monkeypatch.setattr(fp, "get_all_students", lambda: students)
    fp.get_trained_model.clear()
    model = fp.get_trained_model()
    yield model
    fp.get_trained_model.clear()


def test_model_trains_svm_for_two_students(two_student_model):
    assert two_student_model is not None
    assert two_student_model["classes"] == [1, 2]
    assert two_student_model["clf"] is not None
    assert len(two_student_model["embeddings_by_class"][1]) == 1


def test_model_without_students_is_none(monkeypatch):
    monkeypatch.setattr(fp, "get_all_students", lambda: [])
    fp.get_trained_model.clear()
    assert fp.get_trained_model() is None


def test_model_skips_invalid_embeddings(monkeypatch):
    students = [
        {"student_id": 1, "face_embedding": [0.1] * 10},
        {"student_id": 2, "face_embedding": None},
        {"student_id": 3, "face_embedding": _unit_vector(3).tolist()},
    ]
    monkeypatch.setattr(fp, "get_all_students", lambda: students)
    fp.get_trained_model.clear()
    model = fp.get_trained_model()
    assert model["classes"] == [3]
    # Only one class -> no SVM, distance matching is used.
    assert model["clf"] is None
    fp.get_trained_model.clear()


def test_match_face_accepts_known_embedding(two_student_model):
    student_id, distance = fp._match_face(_unit_vector(0), two_student_model)
    assert student_id == 1
    assert distance == pytest.approx(0.0)


def test_match_face_rejects_unknown_embedding(two_student_model):
    # Orthogonal to every stored embedding -> distance ~1.41 > 0.6.
    student_id, distance = fp._match_face(_unit_vector(50), two_student_model)
    assert student_id is None
    assert distance > fp.RESEMBLANCE_THRESHOLD


def test_match_face_respects_threshold(two_student_model):
    near = _unit_vector(0)
    near[50] = 0.5  # distance from student 1 = 0.5 -> accepted
    student_id, distance = fp._match_face(near, two_student_model)
    assert student_id == 1
    assert distance == pytest.approx(0.5)

    far = _unit_vector(0)
    far[50] = 0.7  # distance 0.7 -> rejected
    student_id, _ = fp._match_face(far, two_student_model)
    assert student_id is None


def test_predict_attendance_end_to_end(monkeypatch, two_student_model):
    monkeypatch.setattr(fp, "get_face_embeddings", lambda _img: [_unit_vector(0), _unit_vector(50)])
    detected, all_ids, num_faces = fp.predict_attendance(np.zeros((100, 100, 3), dtype=np.uint8))
    assert detected == {1: True}
    assert all_ids == [1, 2]
    assert num_faces == 2


def test_predict_attendance_no_faces(monkeypatch, two_student_model):
    monkeypatch.setattr(fp, "get_face_embeddings", lambda _img: [])
    detected, all_ids, num_faces = fp.predict_attendance(np.zeros((100, 100, 3), dtype=np.uint8))
    assert detected == {}
    assert num_faces == 0


def test_train_classifier_reloads_model(monkeypatch):
    students = [{"student_id": 1, "face_embedding": _unit_vector(0).tolist()}]
    monkeypatch.setattr(fp, "get_all_students", lambda: students)
    fp.get_trained_model.clear()
    assert fp.get_trained_model()["classes"] == [1]

    students.append({"student_id": 2, "face_embedding": _unit_vector(1).tolist()})
    assert fp.train_classifier() is True
    assert fp.get_trained_model()["classes"] == [1, 2]
    fp.get_trained_model.clear()


def test_image_normalization_handles_formats():
    rgba = np.zeros((64, 64, 4), dtype=np.uint8)
    assert fp._to_rgb_array(rgba).shape == (64, 64, 3)

    gray = np.zeros((64, 64), dtype=np.uint8)
    assert fp._to_rgb_array(gray).shape == (64, 64, 3)

    floats = np.full((64, 64, 3), 0.5, dtype=np.float32)
    converted = fp._to_rgb_array(floats)
    assert converted.dtype == np.uint8
    assert int(converted.max()) == 127

    assert fp._to_rgb_array(np.zeros((10, 10, 3), dtype=np.uint8)) is None
    assert fp._to_rgb_array(np.array([])) is None
    assert fp._to_rgb_array(None) is None


def test_face_embeddings_rejects_invalid_image():
    assert fp.get_face_embeddings(np.zeros((10, 10, 3), dtype=np.uint8)) == []
