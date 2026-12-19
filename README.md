# MGSE — Macro Grocery Search Engine

[![CI](https://github.com/joshcodesverylot/Macro-grocery-search-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/joshcodesverylot/Macro-grocery-search-engine/actions/workflows/ci.yml)

**Try it live:** [joshcodesverylot.github.io/Macro-grocery-search-engine](https://joshcodesverylot.github.io/Macro-grocery-search-engine/) · API docs: [mgse-api-976350324339.asia-south1.run.app/docs](https://mgse-api-976350324339.asia-south1.run.app/docs)

> The first request after a quiet period can take 10–20 s while a container starts and loads the embedding model.

Australian meal generator: hybrid retrieval (MongoDB filters + local embeddings) → Gemini structured draft → scipy gram optimiser → FastAPI + React UI.

Generates **one meal per request** against NRAUS prices and AUSNUT 2023 nutrition.

**Learning log:** study notes from building this project are in [docs/LEARNINGS.md](docs/LEARNINGS.md).

---

## Prerequisites

- **Python 3.13** (the version CI and the Docker image use)
- **Node.js 22** (for the frontend)
- **MongoDB**, either running locally on `mongodb://localhost:27017/` (the default) or a MongoDB Atlas cluster via `MONGODB_URI`
- **Docker Desktop** (optional, to run the API in a container)
- A **Gemini API key** ([Google AI Studio](https://aistudio.google.com/apikey))

---

## 1. Clone and enter the project

```powershell
cd C:\Users\joshu\OneDrive\Desktop\Joshua\cs\etl
```

(Or clone your GitHub repo and `cd` into it.)

---

## 2. Create a Python virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

| File | Contains | Used by |
|------|----------|---------|
| `requirements.txt` | What the API needs at runtime, pinned | The Docker image |
| `requirements-ingest.txt` | + `pandas`, `openpyxl` for loading data | Your laptop |
| `requirements-dev.txt` | + `pytest` | Your laptop and CI |

Keep this venv activated for all Python commands below.

---

## 3. Configure `.env`

Create a `.env` file in the project root (same folder as `api.py`):

```env
GEMINI_API_KEY=your-key-here
GEMINI_MODEL=gemini-3.5-flash-lite

# Optional. Defaults shown; set MONGODB_URI to an Atlas connection string to use the cloud database.
# MONGODB_URI=mongodb://localhost:27017/
# ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

`.env` is gitignored. Every setting that differs between your laptop and the server is read from the environment, so the code is identical everywhere.

If `gemini-3.5-flash-lite` is busy or unavailable, try another model from the Gemini docs (e.g. `gemini-flash-lite-latest`).

---

## 4. Load data into MongoDB (first time, or after dataset changes)

Datasets live in `datasets/`. Close any Excel files that have them open, then:

```powershell
python ingestion.py
python embed.py
```

- `ingestion.py` — joins NRAUS prices with AUSNUT nutrients, upserts into `nutrition_db.products`
- `embed.py` — writes `all-MiniLM-L6-v2` embeddings onto each product (required after every ingestion, because ingestion replaces documents)

Expect on the order of **~376** products with embeddings.

Quick check:

```powershell
python -c "from pymongo import MongoClient; c=MongoClient()['nutrition_db']['products']; print(c.count_documents({'embedding': {'$exists': True}}))"
```

---

## 5. Start the API

```powershell
uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

Wait until you see `Application startup complete` (the embedding model can take a few seconds on first load).

| URL | Purpose |
|-----|---------|
| http://127.0.0.1:8000/docs | Interactive API docs |
| http://127.0.0.1:8000/health | MongoDB + Gemini key readiness |

---

## 6. Start the frontend

New terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually **http://127.0.0.1:5173**).

The UI talks to `http://127.0.0.1:8000` (override with `VITE_API_URL` if needed).

---

## Everyday run (after setup)

**Terminal 1 — API**

```powershell
cd C:\Users\joshu\OneDrive\Desktop\Joshua\cs\etl
.\venv\Scripts\Activate.ps1
uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — UI**

```powershell
cd C:\Users\joshu\OneDrive\Desktop\Joshua\cs\etl\frontend
npm run dev
```

MongoDB must already be running.

---

## Optional: evaluation harness (CV metrics)

With the API dependencies available (MongoDB + `.env`), from the project root:

```powershell
python evaluate.py
```

Runs ~30 fixed meal requests and writes `eval_results.csv` plus a console summary (valid first-draft rate, feasibility, retries, latency). This calls Gemini many times and can take several minutes.

---

## Optional: smoke-test pieces

```powershell
python retrieval.py          # hybrid search demos
python planner.py            # one dinner end-to-end
python playground_meal.py    # Pydantic + optimiser only (no LLM)
```

---

## Tests

```powershell
pytest -v
```

9 offline tests cover `optimizer.py` and `models.py`. They need no database, Gemini key or internet, so they also run in CI on every push.

---

## Run the API in Docker

```powershell
docker build -t mgse .
docker run --env-file .env -p 8000:8080 mgse
```

Then open http://127.0.0.1:8000/health. The image contains Python, CPU-only PyTorch, the pinned dependencies and the MiniLM model, but no secrets: they are passed in at run time.

---

## Deployment

```
Browser ──► GitHub Pages (React UI) ──► Cloud Run, asia-south1 (FastAPI + MiniLM) ──► MongoDB Atlas, Mumbai
                                                   │                                  └─► Gemini API
                                                   └── secrets from Google Secret Manager

git push to main ──► GitHub Actions: tests ──► build image ──► Artifact Registry ──► Cloud Run deploy ──► check /health
                                          └──► build React UI with the API URL ──► GitHub Pages
```

| Piece | Where | Notes |
|-------|-------|-------|
| API | Google Cloud Run, `asia-south1` | 2 GiB memory, max 2 instances, scales to zero |
| Image | Artifact Registry `asia-south1-docker.pkg.dev/mgse-517914/mgse/api` | Tagged with the commit SHA |
| Database | MongoDB Atlas, Mumbai | API connects as a read-only user; data loaded once from a laptop with a separate read-write user |
| Secrets | Google Secret Manager | `gemini-api-key`, `mongodb-uri`; the runtime service account can read only these two |
| Frontend | GitHub Pages | `VITE_API_URL` is baked in at build time |
| CI/CD | `.github/workflows/ci.yml` | Deploys only from `main`, only after tests pass |

GitHub Actions authenticates to Google with **Workload Identity Federation**: each run gets a short-lived token tied to this repo's `main` branch, so no long-lived key is stored anywhere.

---

## Project layout (main files)

| Path | Role |
|------|------|
| `ingestion.py` | ETL → MongoDB |
| `embed.py` | Sentence-transformer embeddings |
| `retrieval.py` | Hybrid search |
| `models.py` | Pydantic request/response schemas |
| `optimizer.py` | `scipy.optimize.linprog` portion sizes |
| `llm.py` | Gemini structured `MealDraft` |
| `planner.py` | Search → draft → validate → optimise |
| `api.py` | FastAPI |
| `evaluate.py` | Batch evaluation |
| `frontend/` | Vite + React + TypeScript UI |
| `tests/` | pytest suite (optimiser + schemas) |
| `Dockerfile`, `.dockerignore` | API container image |
| `.github/workflows/ci.yml` | Test, build, deploy API and frontend |
| `datasets/` | NRAUS + AUSNUT Excel sources |

---

## Troubleshooting

| Symptom | What to try |
|---------|-------------|
| `API unreachable` on the UI | Start uvicorn; wait for startup to finish; refresh the page |
| `GEMINI_API_KEY is not set` | Add the key to `.env` and restart uvicorn |
| Gemini `503` / high demand | Wait and retry, or change `GEMINI_MODEL` in `.env` |
| Gemini `404` model not found | Use a current model id from the Gemini docs |
| Empty / odd search results | Re-run `ingestion.py` then `embed.py` |
| `openpyxl` / Excel errors | `pip install openpyxl`; close Excel lock files (`~$...`) |
| Frontend CORS errors | API must allow `http://localhost:5173` (already set in `api.py`) |

---

## Notes

- Prices are a **Dec 2020 NRAUS** snapshot (Coles/Woolworths NSW), not live supermarket prices.
- Nutrition is from **AUSNUT 2023**, joined via the official 2011–13 matching file.
- This prototype generates **one meal** per request (not a full day/week plan).

## Future implementation
- Generate more meal plans for a week, more like a comprehensive meal planner.
- Some more Front-end changes.
- Quality of code optimizations.
- Parse realtime data.
