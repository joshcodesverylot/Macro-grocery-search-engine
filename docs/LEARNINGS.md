# Learning notes — MGSE

Personal study notes written while building this project. Kept as a learning log for the README / CV story. Spelling and structure lightly cleaned; ideas are original.

---

## What the project does

Recommends what to eat based on macro targets, using ingredients with Australian supermarket prices, while staying within budget.

---

## ETL — Extract, Transform, Load

Like taking raw resources, building something from them, then delivering the result.

1. **Extract** — pull raw data  
2. **Transform** — clean / join / reshape  
3. **Load** — deliver into a store (here: MongoDB)

There are many ways to run this pipeline; the idea is the same.

### How this project’s ETL evolved

**Original idea:** scrape with Playwright → transform with pandas → load into MongoDB → use vectors for search.

**What we actually shipped:** static Australian datasets (no live Coles scrape), because supermarket sites block bots.

Australian sources don’t give price + nutrition in one file, so we join:

- **2020 NRAUS** — category cost / prices  
- **AUSNUT 2023** — nutrients (bridged via the 2011–13 matching file)

`price_per_100g` is derived from pack size and cost.

When exact matching fails, we use food codes and **difflib** similarity between official 2011–13 names and 2023 names.

---

## The semantic gap and vectors

In a normal database you can store binary data, metadata, and tags — but that often misses **semantic** meaning (how humans understand relatedness).

That gap between how computers store data and how humans understand it is the **semantic gap**.

**Vector embeddings** help close it: similar items sit close together in vector space; dissimilar items sit far apart. You search by similarity, not only exact keywords.

Embeddings can represent text, images, audio, etc. Dimensions of each vector come from the **embedding model** that produced them (e.g. 384 dims for `all-MiniLM-L6-v2`).

### Word embeddings

Turn words into numbers. Used for:

- text classification  
- NER (named entity recognition)  
- word similarity  
- Q&A  

Typical prep: tokenize text; often drop stop words / punctuation.

### Cosine similarity

Measures how aligned two vectors are:

\[
\cos\theta = \frac{A \cdot B}{\|A\| \,\|B\|}
\]

With **normalized** embeddings, cosine similarity is just a **dot product**.

---

## Hybrid search

**Keyword scoring** — exact matches; precise; weak on synonyms / vocabulary mismatch.  
**Vector scoring** — meaning and context; can blur fine distinctions (e.g. “Python 2” vs “Python 3”).

Ways to combine them:

- **Alpha weighting** — normalize both scores, blend with a weight  
- **Reciprocal Rank Fusion** — ignore raw scores; fuse by rank  

**This project:** MongoDB numeric / category **pre-filter**, then numpy vector ranking on remaining products (filter-then-search). Softmax / roaring bitmaps / Pinecone-style ANN are useful at large scale; with a few hundred products, brute-force dot product is enough.

---

## Pipeline scripts (what each file does)

| Script | Role |
|--------|------|
| `ingestion.py` | Extract four Excel sheets with pandas, transform/join, load into MongoDB |
| `embed.py` | Encode each product’s `search_text` with `all-MiniLM-L6-v2` (384-D, normalized), store on the Mongo doc |
| `retrieval.py` | Apply Mongo filters, drop duplicate `search_text` (keep cheapest), rank by semantic similarity to the query |
| `models.py` | Pydantic schemas for requests and meals |
| `optimizer.py` | Linear programming for exact grams (protein / kcal / budget) |
| `llm.py` | Gemini structured JSON → `MealDraft` |
| `planner.py` | Search → draft → validate IDs → optimise → meal |
| `api.py` | FastAPI HTTP layer |
| `evaluate.py` | Batch metrics for the CV story |

### Embeddings detail

`all-MiniLM-L6-v2` is a small model that runs on CPU. It downloads once and is cached. Texts go through `model.encode` in batches; each becomes 384 numbers on the unit sphere so cosine ≈ dot product.

---

## Pydantic

Library for validation and settings using type hints. `BaseModel` defines structure and rules. Used so Gemini’s JSON must match `MealDraft` / the API’s `MealRequest`.

In `playground_meal.py`: reject bad grams (e.g. 0 g), made-up product IDs, broken JSON; then linprog adjusts portions. Failures feed back into retries.

---

## Playwright (studied, then deprioritized)

Headless browser automation for scraping. Useful in general; dropped for Coles/Woolworths because of bot protection. Static datasets replaced scraping for the MVP.

---

## FastAPI and Uvicorn (surface level)

- **FastAPI** — routes (`GET` / `POST`) that take/return Pydantic models as JSON  
- **Uvicorn** — the ASGI server that actually listens (e.g. `uvicorn api:app --reload`)  
- **`/docs`** — auto UI to try endpoints  
- **CORS** — allows the Vite app on port 5173 to call the API  

---

## UI goals (implemented in spirit)

- Toggle protein, calories, budget  
- Quick vs cook mode  
- “Something else” / swap when results are repetitive (e.g. all cereal)  
- Saved targets in localStorage  

---

## Open questions from early notes

- Would a scraper constantly update the DB?  
- Store historical prices for trends, or too expensive?  
- How often to scrape?  

These matter more if we add live prices later (e.g. FreshCrawl). The MVP uses a fixed Dec 2020 price snapshot.

**MapReduce?** Not used. Aggregation is pandas + Mongo queries + numpy ranking.

---

## Deployment (Dec 2026)

Answer each prompt in 2–3 sentences of your own, then delete the prompt line.

### Why deploy at all
> Prompt: what has to exist for a stranger's 2am request to get a meal back, and why couldn't my laptop be it?

### Config lives in the environment
> Prompt: why is `localhost` wrong on a server, and why do the database address and API key go in environment variables instead of code?

### Separating compute from data
> Prompt: why does the data live in Atlas instead of next to the API, and how did it get there?

### Least privilege
> Prompt: why two database users (`mgse-loader`, `mgse-api`), and why can the Cloud Run robot read only two secrets?

### Pinning and packaging
> Prompt: what goes wrong without pinned versions, and what's the difference between a Dockerfile, an image and a container?

### Why the model is baked into the image
> Prompt: what would happen on a cold start if the container downloaded MiniLM from Hugging Face instead?

### 127.0.0.1 vs 0.0.0.0
> Prompt: why did `python api.py` work on my laptop but not inside the container?

### Tests and CI
> Prompt: what do the tests check without Gemini or Mongo, and why only check that a message starts with "targets conflict"?

### Keyless deploys
> Prompt: why Workload Identity Federation instead of a key file stored in GitHub?

### Frontend config is baked at build time
> Prompt: why does `VITE_API_URL` have to be set when `npm run build` runs, and why is the CORS origin `https://joshcodesverylot.github.io` with no path?

### Trade-offs I'd revisit in production
> Prompt: Atlas allows `0.0.0.0/0`; cold starts; what would I change with a real budget?

---

## Future implementation

- More than one meal — e.g. a **full week** of meals (currently one meal per request)  
- Saved favourites, personalisation, public deploy  
- Optional: price history graphs  

---

## Timeline note (from original scratch file)

Left off at `llm.py`; next was `planner.py` and `api.py` — those are now built, plus the React UI and `evaluate.py`.
