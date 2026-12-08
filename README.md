# Ad Agent MVP

Terminal-first pipeline: website URL -> brand context -> UGC ad scripts -> AI talking-avatar video.

No UI on purpose. Validate quality here before building anything on top.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# fill in ANTHROPIC_API_KEY, FIRECRAWL_API_KEY, HEYGEN_API_KEY in .env
```

## Usage

Run each stage standalone while iterating on prompts (cheapest way to debug):

```bash
python -m pipeline.scraper https://example.com
python -m pipeline.brand_extractor https://example.com
python -m pipeline.script_generator outputs/<run>/brand_context.json
```

Run the full pipeline, text-only (no video cost):

```bash
python cli.py https://example.com --skip-video
```

Run the full pipeline with video (find avatar_id/voice_id in your HeyGen dashboard):

```bash
python cli.py https://example.com --avatar-id abc123 --voice-id xyz789
```

Every run writes intermediate artifacts to `outputs/<slug>-<timestamp>/` -
scraped content, brand JSON, scripts, and video URL - so you can inspect
each stage without re-running earlier steps.

## Validation gate before building UI

Before touching a frontend:
1. Run this against 15-20 real, varied sites (SaaS, e-commerce, apps).
2. Read every brand_context.json - would a human marketer agree with it?
3. Read every script - does it sound like a real person, not an ad?
4. Only then spend money on video generation for the best scripts.
5. If scripts are consistently good, build the thin Next.js UI next.
   If not, go back and rewrite the few-shot examples in script_generator.py
   or the extraction prompt in brand_extractor.py - that's where quality
   actually lives, not in infrastructure.

## Known gaps / next steps

- `FEW_SHOT_EXAMPLES` in `script_generator.py` are placeholders - replace
  with real, hand-picked high-performing UGC scripts.
- HeyGen API payload shape should be double-checked against current docs -
  video-gen APIs iterate their schemas often.
- No retry/backoff on API calls yet - fine for manual iteration, add before
  any UI wraps this.
- No cost tracking - worth logging token/API spend per run once you're
  running this at volume.
