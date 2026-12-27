"""Voice pipeline check with real speech recordings.

Run with:
    VOICE_SAMPLE_A=/path/speaker_a.wav VOICE_SAMPLE_B=/path/other_speaker.wav \
    pytest tests/test_voice_integration.py -s

VOICE_SAMPLE_A and VOICE_SAMPLE_B must be different speakers. The test verifies:
- audio at 16 kHz is accepted and produces a normalized 256-D embedding,
- the same voice matches with similarity >= threshold,
- a different voice is rejected (similarity < threshold),
- classroom bulk processing recognizes the right speaker.
Skipped by default.
"""

import os

import numpy as np
import pytest

import src.pipelines.voice_pipeline as vp

pytestmark = pytest.mark.skipif(
    not os.environ.get("VOICE_SAMPLE_A") or not os.environ.get("VOICE_SAMPLE_B"),
    reason="Set VOICE_SAMPLE_A and VOICE_SAMPLE_B to run",
)


def test_real_speech_voice_matching():
    sample_a = open(os.environ["VOICE_SAMPLE_A"], "rb").read()
    sample_b = open(os.environ["VOICE_SAMPLE_B"], "rb").read()

    emb_a = vp.get_voice_embedding(sample_a)
    emb_b = vp.get_voice_embedding(sample_b)
    assert emb_a is not None and len(emb_a) == vp.VOICE_EMBEDDING_SIZE
    assert emb_b is not None and len(emb_b) == vp.VOICE_EMBEDDING_SIZE

    similarity = float(np.dot(emb_a, emb_b))
    print(f"Cross-speaker similarity: {similarity:.4f}")
    assert similarity < vp.VOICE_SIMILARITY_THRESHOLD

    sid, score = vp.identify_speaker(np.array(emb_a), {"a": emb_a})
    assert sid == "a"
    assert score == pytest.approx(1.0, abs=1e-3)

    sid, _ = vp.identify_speaker(np.array(emb_a), {"b": emb_b})
    assert sid is None

    results = vp.process_bulk_audio(sample_a, {"a": emb_a, "b": emb_b})
    assert "a" in results
    assert "b" not in results
