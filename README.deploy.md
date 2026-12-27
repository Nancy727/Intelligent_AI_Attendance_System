# Deployment Guide (GazeHum)

## Render (recommended: Docker Web Service)

### Option A: Blueprint (uses `render.yaml`)

1. Push the code to GitHub branch `main`.
2. Open the Render dashboard, choose **New > Blueprint**, and connect the repository.
3. Render creates the service `gazehum-attendance` from `render.yaml`:
   - Runtime: Docker
   - Dockerfile: `./Dockerfile`
   - Health check: `/_stcore/health`
4. Enter the secret values when prompted (or later in **Environment**):
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
   - `APP_URL` (the public `https://...onrender.com` URL)
5. Deploy and open the public URL. Check `https://<service>.onrender.com/_stcore/health` returns `ok`.

### Option B: Manual Web Service

- Runtime: **Docker**
- Dockerfile path: `./Dockerfile`
- Port: Render sets `PORT` (default 10000). The image binds `0.0.0.0:$PORT`. Do not hardcode the port.
- Health check path: `/_stcore/health`
- Environment variables: `SUPABASE_URL`, `SUPABASE_KEY`, `APP_URL` (optional `LOG_LEVEL`)

### Database

- Apply `supabase_schema.sql` on a fresh Supabase project.
- On an existing project, run the migration block at the end of `supabase_schema.sql` to add the unique attendance constraint.
- Data lives in Supabase, so Render restarts and redeploys keep all students, subjects, enrollments, and attendance records.

### Post-deploy checklist

1. `GET /_stcore/health` returns `ok`.
2. Register a teacher, log in, and create a subject.
3. Open the student portal, register with the camera, then log in with FaceID.
4. Take attendance from photos; save it; confirm it shows in Attendance Records.
5. Confirm duplicate save of the same session adds no rows.
6. Confirm the join link/QR uses `APP_URL`.

## Local Docker

```bash
# build
docker build -t gazehum:latest .

# run with a local env file (never bake secrets into the image)
docker run --rm -p 8501:8501 \
  -e SUPABASE_URL=... -e SUPABASE_KEY=... -e APP_URL=http://localhost:8501 \
  gazehum:latest
```

The container exposes port 8501 by default and honors `PORT` when set.

## Docker Compose

```bash
docker compose up --build -d
```

Compose mounts `.streamlit/secrets.toml` read-only and maps port 8501. The app reads environment variables first, so prefer passing `SUPABASE_URL` and `SUPABASE_KEY` via environment.

## Image optimization notes

- Multi-stage build: compilers (`build-essential`, `cmake`) stay in the builder stage; the runtime image is `python:3.11-slim` with only ffmpeg and GL/X libraries.
- `torch` is resolved from the PyTorch CPU wheel index (`+cpu`) instead of the multi-GB CUDA build.
- `dlib-bin` provides a prebuilt dlib wheel (no source compile at runtime).
- `.dockerignore` excludes `.git`, `venv`, `tests`, `data`, `logs`, `.env*`, and `secrets.toml`.
- Non-root `appuser` runs the app.
- `HEALTHCHECK` calls `/_stcore/health` using the `PORT` variable.

## Kubernetes (optional)

```bash
kubectl create secret generic gazehum-secrets \
  --from-literal=SUPABASE_URL='...' --from-literal=SUPABASE_KEY='...'
kubectl apply -f k8s/pvc.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

Keep secrets out of `k8s/secret.yaml` (the checked-in file contains placeholders only).
