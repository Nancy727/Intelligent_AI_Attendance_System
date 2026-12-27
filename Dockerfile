# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Stage 1: build wheels. Compilers and headers stay in this stage only.
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./

# The PyTorch CPU index is added first so pip resolves the small CPU build of
# torch instead of the multi-GB CUDA build from PyPI. The CPU wheel carries a
# local version tag (+cpu), which pip prefers over the plain release.
RUN python -m pip install --upgrade pip setuptools wheel \
    && python -m pip wheel --wheel-dir /wheels \
        --extra-index-url https://download.pytorch.org/whl/cpu \
        --prefer-binary \
        -r requirements.txt


# ---------------------------------------------------------------------------
# Stage 2: runtime image. No compilers, no build cache, no secrets.
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    PORT=8501

WORKDIR /app

# Runtime-only shared libraries for OpenCV/dlib/audio decoding.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ffmpeg \
        libgl1 \
        libglib2.0-0 \
        libsm6 \
        libxext6 \
        libxrender1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /wheels /wheels
COPY requirements.txt ./

RUN python -m pip install --no-index --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

# Non-root runtime user.
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /app/.streamlit /app/data /app/logs /app/models \
    && chown -R appuser:appuser /app

# Copy only the runtime surface. Secrets and local data are excluded by .dockerignore
# and must be provided at runtime through environment variables.
COPY --chown=appuser:appuser app.py ./
COPY --chown=appuser:appuser src ./src
COPY --chown=appuser:appuser assets ./assets
COPY --chown=appuser:appuser .streamlit/config.toml ./.streamlit/config.toml

USER appuser

EXPOSE 8501

# Platform health check. Render uses /_stcore/health via render.yaml; this
# HEALTHCHECK covers local Docker and other runtimes as well.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '8501') + '/_stcore/health', timeout=4)"

# Bind to all interfaces and honor the PORT variable (Render sets PORT=10000).
CMD ["sh", "-c", "exec streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true"]
