# AdDiva

**Paste a brand URL, get UGC ad scripts that sound human.**

AdDiva reads any brand's website, writes a performance-marketing brief, and drafts three talking-head UGC ad scripts, each in a different proven format (Skeptic Convert, Cost Breakdown, Honest Try-On, Before-and-After, Authority Recommendation). The pipeline can also render the chosen script as an AI-avatar video through HeyGen, with the presenter picked to fit the brand.

- **Live demo:** https://addiva.onrender.com (the free API sleeps when idle, so the first run can take ~30s to wake it)
- Built with Claude Sonnet (brief + scripts), Firecrawl (scraping), FastAPI, and Next.js.

## Screenshots

![AdDiva landing page: paste a brand URL, get ads that sound human](docs/screenshots/hero.jpg)

![Demo window: the steps of a Snitch run beside the rendered 9:16 video](docs/screenshots/demo.jpg)

![Results page for Rhode Skin: rendered video, brand brief and three scripts](docs/screenshots/results.jpg)

## Why it exists

Small D2C brands need a lot of short-form UGC creative, and briefing creators is slow. I wanted to test one product question: can a single URL hold enough signal to write ads a marketer would actually run? Most of the work went into the prompts (the brief schema and the few-shot archetypes), not the plumbing.

## How it works

```
URL ──► Firecrawl scrape ──► Claude: brand brief (JSON) ──► Claude: 3 scripts (JSON) ──► [HeyGen avatar video]
```

| Stage | File | Notes |
|---|---|---|
| Scrape | `pipeline/scraper.py` | Main content only; fails clearly on JS-only or blocked sites |
| Brand brief | `pipeline/brand_extractor.py` | Audience, pain point, benefits, proof, tone, CTA, colour, delivery emotion |
| Scripts | `pipeline/script_generator.py` | 5 archetypes as few-shot examples; the model picks the 3 that fit |
| Avatar pick | `pipeline/avatar_selector.py` | Whole-word tag match over the brief, filtered by audience gender, against 7 avatars in `config/avatars.json`; no LLM call |
| Video | `pipeline/video_generator.py` | HeyGen v3 API; off unless `VIDEO_ENABLED=true` |

The web app is a static Next.js export (`frontend/`) plus a small FastAPI backend (`server.py`). Seven example runs ship with the site as static JSON (`frontend/public/examples/`), five with a rendered video (`frontend/public/videos/`), so visitors can browse real outputs at zero cost.

### Public demo guardrails

- Video rendering is on but capped at **1 per visitor per day** and **3 per day in total** (`MAX_VIDEOS_PER_IP` / `MAX_VIDEOS_PER_DAY`). Set `VIDEO_ENABLED=false` to switch it off.
- Live runs are capped at **1 per visitor per day** and **10 per day in total** (`limits.py`, set by env vars). The daily total is the hard spend cap.
- Bad URLs (localhost, raw IPs, junk) are rejected before any paid call.
- If HeyGen rejects the account (no credit, plan paused, key revoked), the server switches video off by itself and visitors see an "MVP, video temporarily turned off" message. It resets on restart.
- A run that fails gives the visitor their run back, and the error says whether the site couldn't be read or the problem was on our side.

## Run it locally

Needs Python 3.12+ and Node 20+.

```bash
# backend
python -m venv venv
venv/Scripts/python -m pip install -r requirements-dev.txt   # macOS/Linux: venv/bin/python
cp .env.example .env        # fill in the keys
venv/Scripts/python -m uvicorn server:app --reload --port 8000

# front end (second terminal)
cd frontend
npm install
npm run dev                 # http://localhost:3000
```

CLI, without the UI (handy for prompt iteration):

```bash
python cli.py https://example.com --skip-video
python video_only.py --latest            # needs HEYGEN_API_KEY
```

Tests (all paid APIs are mocked):

```bash
venv/Scripts/python -m pytest -q
```

To change the featured examples, edit `EXAMPLE_RUNS` in `scripts/build_examples.py` and run it. It copies runs from `outputs/`, which is gitignored.

## Environment variables

| Variable | Needed for | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | brief + scripts | required |
| `FIRECRAWL_API_KEY` | scraping | required |
| `HEYGEN_API_KEY` | video | only if `VIDEO_ENABLED=true` |
| `VIDEO_ENABLED` | turn the video step on | `false` |
| `MAX_JOBS_PER_IP` / `MAX_JOBS_PER_DAY` | live-run caps | `1` / `10` |
| `MAX_VIDEOS_PER_IP` / `MAX_VIDEOS_PER_DAY` | video caps | `1` / `3` |
| `ALLOWED_ORIGINS` | CORS, comma-separated | `http://localhost:3000` |
| `ALLOWED_ORIGIN_REGEX` | CORS by pattern (Render) | unset |
| `NEXT_PUBLIC_API_BASE` | front end → API (build time) | `http://localhost:8000` |

## Deploy

`render.yaml` is a Render Blueprint with two free services: `addiva` (static site) and `addiva-api` (Python). Create it from the repo in the Render dashboard, then enter `ANTHROPIC_API_KEY`, `FIRECRAWL_API_KEY` and `HEYGEN_API_KEY` there. The free API sleeps after 15 idle minutes; the site pings it on load and tells the visitor if it's waking up.

## Known limitations

- Job state and usage caps live in memory, so they reset when the API restarts or sleeps.
- Per-visitor caps go by IP, which can be shared or spoofed. The daily total is the real backstop.
- Some sites block scrapers or render only with JavaScript; those runs fail with a friendly message.
- The brand colour is the model's guess from page text, not read from CSS.
