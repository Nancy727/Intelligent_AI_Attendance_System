"""Voice enrollment and speaker identification pipeline.

Model stack (unchanged from the original project):
- librosa for audio loading at 16 kHz mono
- resemblyzer for 256-D speaker embeddings and preprocessing
- cosine similarity against stored voice embeddings

Threshold note: resemblyzer embeddings are L2-normalized, so the dot product
is the cosine similarity. 0.75 is resemblyzer's usual verification threshold;
the original code used 0.65, which accepts more look-alike voices.
"""

from __future__ import annotations

import io
import logging

import librosa
import numpy as np
import streamlit as st
from resemblyzer import VoiceEncoder, preprocess_wav

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
MIN_AUDIO_SECONDS = 0.6
VOICE_EMBEDDING_SIZE = 256
VOICE_SIMILARITY_THRESHOLD = 0.75
SILENCE_PEAK_THRESHOLD = 1e-4


@st.cache_resource
def load_voice_encoder():
    try:
        return VoiceEncoder()
    except Exception as exc:
        logger.exception("Could not load the voice encoder")
        raise RuntimeError("Voice recognition model could not be loaded.") from exc


def _load_audio(audio_bytes):
    """Decode audio bytes to a 16 kHz mono float32 array, or None if unusable."""
    if not audio_bytes:
        return None
    try:
        audio, _ = librosa.load(io.BytesIO(audio_bytes), sr=SAMPLE_RATE, mono=True)
    except Exception:
        logger.exception("Could not decode audio")
        return None

    audio = np.asarray(audio, dtype=np.float32).ravel()
    if audio.size < int(SAMPLE_RATE * MIN_AUDIO_SECONDS):
        return None
    if not np.all(np.isfinite(audio)):
        return None
    if float(np.max(np.abs(audio))) < SILENCE_PEAK_THRESHOLD:
        return None
    return audio


def _normalize(vector):
    vector = np.asarray(vector, dtype=np.float32).ravel()
    if vector.size == 0 or not np.all(np.isfinite(vector)):
        return None
    norm = float(np.linalg.norm(vector))
    if norm == 0.0:
        return None
    return vector / norm


def get_voice_embedding(audio_bytes):
    """Return an L2-normalized 256-D voice embedding list, or None on failure."""
    audio = _load_audio(audio_bytes)
    if audio is None:
        logger.info("Voice enrollment skipped: audio missing, too short, or silent")
        return None

    try:
        encoder = load_voice_encoder()
        wav = preprocess_wav(audio, source_sr=SAMPLE_RATE)
        if wav.size == 0:
            return None
        embedding = _normalize(encoder.embed_utterance(wav))
    except Exception:
        logger.exception("Voice embedding failed")
        return None

    if embedding is None or embedding.size != VOICE_EMBEDDING_SIZE:
        return None
    return embedding.tolist()


def identify_speaker(new_embedding, candidates_dict, threshold=VOICE_SIMILARITY_THRESHOLD):
    """Return (best_student_id or None, best_similarity_score)."""
    if new_embedding is None or not candidates_dict:
        return None, 0.0

    query = _normalize(new_embedding)
    if query is None:
        return None, 0.0

    best_sid = None
    best_score = -1.0

    for sid, stored_embedding in candidates_dict.items():
        if stored_embedding is None:
            continue
        candidate = _normalize(stored_embedding)
        if candidate is None or candidate.size != query.size:
            continue
        similarity = float(np.clip(np.dot(query, candidate), -1.0, 1.0))
        if similarity > best_score:
            best_score = similarity
            best_sid = sid

    if best_sid is not None and best_score >= threshold:
        return best_sid, best_score
    return None, max(best_score, 0.0)


def process_bulk_audio(audio_bytes, candidates_dict, threshold=VOICE_SIMILARITY_THRESHOLD):
    """Identify speakers across voiced segments in one classroom recording."""
    if not candidates_dict:
        return {}

    audio = _load_audio(audio_bytes)
    if audio is None:
        logger.info("Bulk voice processing skipped: audio unusable")
        return {}

    try:
        encoder = load_voice_encoder()
        segments = librosa.effects.split(audio, top_db=30)
    except Exception:
        logger.exception("Could not segment classroom audio")
        return {}

    identified_results = {}
    min_segment = SAMPLE_RATE * MIN_AUDIO_SECONDS

    for start, end in segments:
        if (end - start) < min_segment:
            continue
        try:
            segment_audio = audio[start:end]
            if float(np.max(np.abs(segment_audio))) < SILENCE_PEAK_THRESHOLD:
                continue
            wav = preprocess_wav(segment_audio, source_sr=SAMPLE_RATE)
            if wav.size == 0:
                continue
            embedding = _normalize(encoder.embed_utterance(wav))
            if embedding is None:
                continue
            sid, score = identify_speaker(embedding, candidates_dict, threshold)
            if sid is not None and (sid not in identified_results or score > identified_results[sid]):
                identified_results[sid] = float(score)
        except Exception:
            logger.exception("Skipped an audio segment that could not be processed")
            continue

    return identified_results
