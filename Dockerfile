# MGSE API image. Each step below is one line of the recipe you designed.
# Build:  docker build -t mgse .
# Run:    docker run --env-file .env -p 8000:8080 mgse

# 1. Start from Linux with Python already installed (same version as the venv).
FROM python:3.13-slim

# Print logs straight away, don't write .pyc files, don't keep pip's download cache,
# and keep the Hugging Face model in a fixed folder we control.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf

WORKDIR /app

# 2. Install dependencies.
# CPU-only torch first: the default Linux build bundles GPU libraries worth gigabytes,
# and Cloud Run has no GPU. sentence-transformers then reuses this torch.
RUN pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu

# Copy ONLY requirements.txt before installing. Docker caches each step, so editing
# api.py later won't re-run this slow install; only a change to requirements.txt will.
COPY requirements.txt .
RUN pip install -r requirements.txt

# 3. Download the embedding model at BUILD time, so it is inside the image.
# Containers then start without contacting Hugging Face at all.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
# From here on, never try to download: if the model were missing we'd rather fail loudly.
ENV HF_HUB_OFFLINE=1

# 4. Copy only the code the API runs. No .env (secrets come from the environment
# at run time), no datasets, no venv, no frontend.
COPY api.py planner.py retrieval.py llm.py optimizer.py models.py ./

# Don't run as root inside the container.
RUN useradd --create-home appuser && chown -R appuser /opt/hf /app
USER appuser

# 5. Start the API. Cloud Run tells the container which port to use via $PORT
# (8080 by default), so read it instead of hardcoding 8000.
ENV PORT=8080
EXPOSE 8080
# "exec" makes uvicorn replace the shell as process 1, so Ctrl+C and Cloud Run's
# shutdown signal (SIGTERM) reach uvicorn instead of being ignored by sh.
CMD ["sh", "-c", "exec uvicorn api:app --host 0.0.0.0 --port ${PORT}"]
