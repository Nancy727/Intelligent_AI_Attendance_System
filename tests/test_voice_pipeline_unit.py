import io

import numpy as np
import pytest
import soundfile as sf

import src.pipelines.voice_pipeline as vp


def _sine_wav_bytes(seconds=2.0, freq=220.0, sr=16000, amplitude=0.1):
    t = np.arange(int(sr * seconds)) / sr
    audio = (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    buffer = io.BytesIO()
    sf.write(buffer, audio, sr, format="WAV")
    return buffer.getvalue()


def _silence_wav_bytes(seconds=2.0, sr=16000):
    buffer = io.BytesIO()
    sf.write(buffer, np.zeros(int(sr * seconds), dtype=np.float32), sr, format="WAV")
    return buffer.getvalue()


@pytest.fixture
def speech_like_audio(monkeypatch):
    """Bypass resemblyzer's VAD trimmer for synthetic tones.

    The voice-activity detector correctly removes pure tones as non-speech.
    For deterministic unit tests we skip that trim step and still run the real
    VoiceEncoder on the synthetic signal.
    """
    monkeypatch.setattr(
        vp, "preprocess_wav", lambda audio, source_sr=None: np.asarray(audio, dtype=np.float32)
    )
    return _sine_wav_bytes


def test_voice_embedding_is_normalized_and_256d(speech_like_audio):
    embedding = vp.get_voice_embedding(speech_like_audio())
    assert embedding is not None
    assert len(embedding) == vp.VOICE_EMBEDDING_SIZE
    assert np.linalg.norm(embedding) == pytest.approx(1.0, abs=1e-4)


def test_voice_embedding_rejects_bad_audio():
    assert vp.get_voice_embedding(None) is None
    assert vp.get_voice_embedding(b"") is None
    assert vp.get_voice_embedding(b"not audio at all") is None
    assert vp.get_voice_embedding(_sine_wav_bytes(seconds=0.2)) is None
    assert vp.get_voice_embedding(_silence_wav_bytes()) is None


def test_voice_embedding_rejects_non_speech_tone():
    # Resemblyzer's VAD trims non-speech audio, so a pure tone yields None.
    assert vp.get_voice_embedding(_sine_wav_bytes()) is None


def test_identify_speaker_matches_same_voice(speech_like_audio):
    embedding = vp.get_voice_embedding(speech_like_audio())
    sid, score = vp.identify_speaker(np.array(embedding), {7: embedding})
    assert sid == 7
    assert score == pytest.approx(1.0, abs=1e-3)


def test_identify_speaker_rejects_different_voice(speech_like_audio):
    embedding = vp.get_voice_embedding(speech_like_audio())
    opposite = (-np.array(embedding)).tolist()
    sid, score = vp.identify_speaker(np.array(embedding), {7: opposite})
    assert sid is None
    assert score == pytest.approx(0.0, abs=1e-3)


def test_identify_speaker_handles_missing_or_invalid_candidates(speech_like_audio):
    assert vp.identify_speaker(None, {1: [0.1] * 256}) == (None, 0.0)
    assert vp.identify_speaker([0.1] * 256, {}) == (None, 0.0)

    embedding = vp.get_voice_embedding(speech_like_audio())
    # Wrong-size and None candidates are skipped, valid candidate still matches.
    sid, score = vp.identify_speaker(np.array(embedding), {1: None, 2: [0.1] * 3, 3: embedding})
    assert sid == 3
    assert score > vp.VOICE_SIMILARITY_THRESHOLD


def test_process_bulk_audio_recognizes_speaker(speech_like_audio):
    audio = speech_like_audio(seconds=3.0)
    embedding = vp.get_voice_embedding(audio)
    results = vp.process_bulk_audio(audio, {1: embedding})
    assert 1 in results
    assert results[1] >= vp.VOICE_SIMILARITY_THRESHOLD


def test_process_bulk_audio_handles_bad_inputs(speech_like_audio):
    audio = speech_like_audio(seconds=3.0)
    embedding = vp.get_voice_embedding(audio)
    assert vp.process_bulk_audio(audio, {}) == {}
    assert vp.process_bulk_audio(None, {1: embedding}) == {}
    assert vp.process_bulk_audio(_silence_wav_bytes(), {1: embedding}) == {}
    assert vp.process_bulk_audio(b"broken", {1: embedding}) == {}
