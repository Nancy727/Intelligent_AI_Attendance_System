"""ML integration test with real face images and the live database.

Run with:
    GAZEHUM_INTEGRATION=1 SUPABASE_URL=... SUPABASE_KEY=... \
    FACE_IMAGE_A=/path/known_person.jpg FACE_IMAGE_B=/path/other_person.jpg \
    pytest tests/test_ml_integration.py -s

Creates one temporary student from FACE_IMAGE_A, checks that:
- the same face is recognized (true positive),
- a different person in FACE_IMAGE_B is rejected (true negative),
- an image with no face reports zero faces,
then deletes the temporary student. Skipped by default.
"""

import os

import numpy as np
import pytest
from PIL import Image

pytestmark = pytest.mark.skipif(
    os.environ.get("GAZEHUM_INTEGRATION") != "1"
    or not os.environ.get("FACE_IMAGE_A")
    or not os.environ.get("FACE_IMAGE_B"),
    reason="Set GAZEHUM_INTEGRATION=1 and FACE_IMAGE_A/FACE_IMAGE_B to run",
)

if os.environ.get("GAZEHUM_INTEGRATION") == "1":
    import src.database.db as db
    import src.pipelines.face_pipeline as fp


def _load_rgb(path):
    return np.array(Image.open(path).convert("RGB"))


def test_real_face_recognition_round_trip():
    image_a = _load_rgb(os.environ["FACE_IMAGE_A"])
    image_b = _load_rgb(os.environ["FACE_IMAGE_B"])

    embeddings_a = fp.get_face_embeddings(image_a)
    assert len(embeddings_a) == 1, "expected exactly one face in FACE_IMAGE_A"
    assert embeddings_a[0].shape == (128,)

    embeddings_b = fp.get_face_embeddings(image_b)
    assert len(embeddings_b) == 1, "expected exactly one face in FACE_IMAGE_B"

    distance_ab = float(np.linalg.norm(embeddings_a[0] - embeddings_b[0]))
    print(f"Euclidean distance between test faces: {distance_ab:.4f}")
    assert distance_ab > fp.RESEMBLANCE_THRESHOLD, "test faces are too similar to verify rejection"

    created = db.create_student("QA Face Test", face_embedding=embeddings_a[0].tolist())
    student_id = created[0]["student_id"]

    try:
        assert fp.train_classifier() is True

        detected_a, all_ids, faces_a = fp.predict_attendance(image_a)
        print(f"Same face -> detected={detected_a}, faces={faces_a}, enrolled={all_ids}")
        assert faces_a == 1
        assert detected_a.get(student_id) is True

        detected_b, _, faces_b = fp.predict_attendance(image_b)
        print(f"Other face -> detected={detected_b}, faces={faces_b}")
        assert faces_b == 1
        assert student_id not in detected_b

        blank = np.full((480, 640, 3), 255, dtype=np.uint8)
        detected_blank, _, faces_blank = fp.predict_attendance(blank)
        print(f"Blank image -> detected={detected_blank}, faces={faces_blank}")
        assert faces_blank == 0
        assert detected_blank == {}
    finally:
        db.delete_student(student_id)
        fp.get_trained_model.clear()
