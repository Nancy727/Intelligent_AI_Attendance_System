# GazeHum: Intelligent AI Attendance System

[![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Supabase](https://img.shields.io/badge/Backend-Supabase-3ECF8E?logo=supabase&logoColor=white)](https://supabase.com/)
[![Python](https://img.shields.io/badge/Language-Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Computer Vision](https://img.shields.io/badge/CV-dlib%20%2B%20face__recognition-1f4e79)](https://github.com/ageitgey/face_recognition)
[![Voice](https://img.shields.io/badge/Voice-resemblyzer-0f766e)](https://github.com/resemble-ai/Resemblyzer)

GazeHum is an attendance platform for academic environments. It pairs a Streamlit frontend with a dlib face-recognition pipeline and an optional resemblyzer voice pipeline, and stores data in Supabase.

## What It Does

- **Home**: landing page that routes users to the student or teacher portal.
- **Student portal**: FaceID login/registration with optional voice enrollment, subject enrollment by code (or QR/join link), attendance history, per-subject analytics, and profile/biometric deletion.
- **Teacher portal**: teacher registration and password login, subject creation with unique codes, class join links and QR codes, classroom photo face attendance, voice attendance, and filtered attendance reports with charts.

## Architecture

```mermaid
flowchart LR
    A[Streamlit UI] --> B[Home / Student / Teacher screens]
    B --> C[Supabase Database]
    B --> D[Face Pipeline]
    B --> E[Voice Pipeline]

    D --> F[dlib Frontal Detector]
    D --> G[Landmark Alignment]
    D --> H[128-D Face Embeddings]
    D --> I[Linear SVM + Euclidean verification]

    E --> J[librosa 16 kHz loading]
    E --> K[resemblyzer 256-D speaker embeddings]
    E --> L[Cosine similarity]

    C --> M[teachers]
    C --> N[students]
    C --> O[subjects]
    C --> P[subject_students]
    C --> Q[attendance_logs]
```

## ML / CV Pipeline and Known Limitations

### Face recognition

1. dlib HOG frontal detector (`upsample=1`) finds faces.
2. dlib 68-point shape predictor aligns each face.
3. dlib face recognition model produces a 128-D embedding. A face is 128-D and a voice embedding is 256-D.
4. A linear SVM is trained over stored student embeddings (`scikit-learn`, no probability calibration).
5. The predicted class is accepted only if the Euclidean distance to that student's embedding is **<= 0.6**.

Design limits to know:

- The detector is frontal-face only. Side profiles, small/distant faces, heavy blur and strong shadows can be missed.
- With only one enrolled student, the SVM cannot train (it needs 2+ classes); the pipeline falls back to distance matching against that student. Any face within 0.6 is then matched to them.
- Distance 0.6 is the same-person threshold from the `face_recognition` library. It is not tuned on a labeled dataset here.
- The SVM + distance check uses the predicted class only. A misclassification is rejected, not reassigned.
- Verified with two different people (1024x1024 and 960x1440 photos): both produced one 128-D face each with Euclidean distance **0.8032** (> 0.6), so the second person is rejected. The first person is recognized after enrollment. A blank image returns 0 faces. These are single-sample checks, not accuracy benchmarks.
- No ground-truth labeled dataset is included, so no accuracy, precision or recall figures are claimed.

### Voice recognition

1. Audio is decoded with librosa at 16 kHz mono.
2. Recordings shorter than 0.6 s, silent recordings, and undecodable audio are rejected.
3. resemblyzer `preprocess_wav` removes non-speech audio with a voice-activity detector; a pure tone produces no embedding.
4. `VoiceEncoder.embed_utterance` returns a 256-D embedding, stored L2-normalized.
5. Matching uses cosine similarity with threshold **0.75** (the original code used 0.65, which accepts more look-alike voices).

Design limits:

- Thresholds are not tuned on a labeled classroom dataset.
- Bulk mode splits audio into voiced segments (`librosa.effects.split`) and identifies each segment independently. Overlapping speakers in one segment can cause misses.
- Verified with real speech recordings: the same voice scores 1.00 (bulk 0.987) and matches; a pitch-shifted voice scores 0.47 and is rejected. Browser WebM/Opus recordings need ffmpeg installed (included in the Docker image).

### Model files

- dlib and resemblyzer model weights ship inside the Python packages (`face_recognition_models`, `resemblyzer`, `torch`). No model files are stored in `models/`, so a container start does not need external model artifacts.
- Model loading is cached per process with `st.cache_resource`. Student enrollments invalidate only the trained face classifier, not the dlib/voice models.

## Setup

Prerequisites: Python 3.11+ (Docker image uses 3.11), a Supabase project.

```bash
pip install -r requirements.txt        # or requirements-dev.txt for tests
```

Create `.env` (copy from `.env.example`) or `.streamlit/secrets.toml`:

```toml
SUPABASE_URL = "https://your-project.supabase.co"
SUPABASE_KEY = "your-supabase-anon-key"
```

Apply `supabase_schema.sql` in the Supabase SQL editor for a fresh database.
For an existing database, run the **MIGRATION FOR AN EXISTING DATABASE** block at the end of `supabase_schema.sql`. It removes duplicate attendance rows and adds the unique constraint `(student_id, subject_id, recorded_at)`.

Run locally:

```bash
streamlit run app.py
```

Optional environment variables:

| Name | Purpose |
| --- | --- |
| `SUPABASE_URL`, `SUPABASE_KEY` | Supabase connection (required) |
| `PORT` | Server port (default 8501; Render sets this) |
| `APP_URL` | Public base URL used in join links and QR codes |
| `LOG_LEVEL` | Logging level, default INFO |

## Testing

```bash
# Offline unit + Streamlit UI smoke tests (43 tests, no network)
pytest tests --ignore=tests/test_integration_supabase.py \
  --ignore=tests/test_ml_integration.py --ignore=tests/test_voice_integration.py

# Live Supabase CRUD and duplicate-attendance test (creates and deletes its own rows)
GAZEHUM_INTEGRATION=1 SUPABASE_URL=... SUPABASE_KEY=... pytest tests/test_integration_supabase.py

# Real face recognition (enrolls a temporary student, then deletes it)
GAZEHUM_INTEGRATION=1 SUPABASE_URL=... SUPABASE_KEY=... \
FACE_IMAGE_A=/path/person_a.jpg FACE_IMAGE_B=/path/person_b.jpg pytest tests/test_ml_integration.py -s

# Real speech check (two different speakers)
VOICE_SAMPLE_A=/path/speaker_a.wav VOICE_SAMPLE_B=/path/speaker_b.wav \
pytest tests/test_voice_integration.py -s
```

## Security and Privacy

- Secrets are read from environment variables first, then `.streamlit/secrets.toml`. Neither file is committed. `.env.example` only contains placeholders.
- Teacher passwords are stored as bcrypt hashes. Teacher accounts require an 8+ character password.
- Student and teacher roles are routed separately in session state; the join-code deep link never switches a signed-in teacher into the student portal.
- Attendance writes are idempotent in the application layer and are also protected by a unique constraint.
- Biometric data: students must give consent before registration. Students can remove their voice profile or delete their profile, which removes their face/voice embeddings and linked enrollment/attendance rows (foreign keys use `ON DELETE CASCADE`).
- Biometric data is stored only in Supabase, never in local files or temp directories.
- **Important limitation**: the Supabase anon key is used from the server. With Row Level Security disabled (as in the schema file), anyone holding the anon key can read the tables, including embeddings. Keep the anon key private. For public production use, enable RLS and move database access to a server-side service role.
- The attendance photo/audio uploaded by a teacher is processed in memory and is not stored by the app.

## Render Deployment (Docker Web Service)

This repository includes `render.yaml` for a Render Blueprint and a multi-stage `Dockerfile`.

1. Push the repository to GitHub (branch `main`).
2. In Render: **New > Blueprint**, connect the GitHub repo. Render reads `render.yaml`.
   - Or create a **Web Service** manually with Runtime **Docker**, Dockerfile path `./Dockerfile`, health check path `/_stcore/health`.
3. Set environment variables in the Render dashboard:
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
   - `APP_URL` = the public Render URL (e.g. `https://gazehum-attendance.onrender.com`), used for QR/join links.
4. Render injects `PORT`; the container binds to `0.0.0.0:$PORT` and health checks `/_stcore/health`.
5. Attendance and enrollment data persist in Supabase, so restarts and redeploys do not lose records.

Notes:

- The Docker build installs the CPU build of PyTorch from the PyTorch CPU index to keep the image smaller, and installs dlib via the prebuilt `dlib-bin` wheel.
- Free Render instances sleep after inactivity; the first request after sleep can be slow while dlib/torch load.
- Live deployment URL: _to be added after deploying from a machine with Render and GitHub access_ (see `README.deploy.md`).

## Repository Layout

- `app.py` - entry point, routing, join-code deep link
- `src/screens/` - home, student, teacher screens
- `src/components/` - sidebar, dialogs, header, footer, subject card
- `src/database/` - Supabase client and data-access functions
- `src/pipelines/` - face and voice inference
- `src/ui/base_layout.py` - shared theme and layout CSS
- `src/utils/logging_config.py` - logging setup
- `tests/` - unit, UI smoke, and opt-in integration tests
- `supabase_schema.sql` - database schema and migration
- `Dockerfile`, `render.yaml`, `.dockerignore`, `.streamlit/config.toml`, `.env.example`

## Credit

Developed by Nancy Kumari for an academic attendance use case.
