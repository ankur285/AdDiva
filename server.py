"""
FastAPI backend wrapping the ad-agent pipeline for the Next.js UI.

Run locally with: uvicorn server:app --reload --port 8000
(from the project root, same folder as cli.py, so the pipeline package and
.env are found)

Uses an in-memory job store - fine for a single small instance. Jobs vanish
when the server restarts; that's expected for this MVP, not a bug.
"""
import json
import os
import re
import threading
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from limits import LimitExceeded, UsageLimiter
from pipeline.avatar_selector import select_avatar
from pipeline.brand_extractor import extract_brand_context
from pipeline.scraper import scrape_site
from pipeline.script_generator import generate_scripts
from pipeline.video_generator import VideoUnavailableError, generate_video

load_dotenv()


def env_flag(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


# --- Config (all from env, see .env.example) ---
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()]
# Optional pattern for hosted front ends whose hostname has a generated suffix.
ALLOWED_ORIGIN_REGEX = os.getenv("ALLOWED_ORIGIN_REGEX") or None
# Off by default: HeyGen is the expensive part. The public demo turns it on, capped below.
VIDEO_ENABLED = env_flag("VIDEO_ENABLED", False)
MAX_JOBS_PER_IP = int(os.getenv("MAX_JOBS_PER_IP", "1"))
MAX_JOBS_PER_DAY = int(os.getenv("MAX_JOBS_PER_DAY", "10"))
MAX_VIDEOS_PER_IP = int(os.getenv("MAX_VIDEOS_PER_IP", "1"))
MAX_VIDEOS_PER_DAY = int(os.getenv("MAX_VIDEOS_PER_DAY", "3"))
OUTPUTS_DIR = os.getenv("OUTPUTS_DIR", "outputs")

# Shown whenever video is off: switched off in config, or tripped below.
VIDEO_PAUSED_MESSAGE = (
    "AdDiva is an MVP project, so AI video generation is temporarily turned off by the creator. "
    "Your script is ready to drop into any avatar tool."
)

# Set when HeyGen says the account can't render (no credit, plan paused, key
# revoked). Turns video off for everyone until the server restarts, so later
# visitors see the message instead of hitting the same failure.
video_tripped = False


def video_available() -> bool:
    return VIDEO_ENABLED and not video_tripped

# Visitor-facing errors. Real details still print to the server log.
# A failed run never counts against the visitor's cap.
# Failure while reading the site: most likely the site itself (blocked, JS-only).
SITE_ERROR = (
    "We couldn't read that site. Some sites block automated reading. "
    "Your free run wasn't used. Try another brand URL, or browse the examples."
)
# Failure after the site was read: our side (AI service down, credits, bad output).
SERVICE_ERROR = (
    "Our AI service hit a problem on our side, not yours. "
    "Your free run wasn't used. Try again later, or browse the examples."
)
VIDEO_ERROR = (
    "The video didn't render on our side. Your video run wasn't used. "
    "Try again later, or browse the examples."
)

job_limiter = UsageLimiter(MAX_JOBS_PER_IP, MAX_JOBS_PER_DAY)
video_limiter = UsageLimiter(MAX_VIDEOS_PER_IP, MAX_VIDEOS_PER_DAY)

app = FastAPI(title="AdDiva API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

# job_id -> job state. This dict IS the database, such as it is.
jobs: dict = {}


def slugify(url: str) -> str:
    slug = re.sub(r"https?://", "", url)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", slug).strip("-")
    return slug[:50]


def normalize_url(raw: str) -> str:
    """Accept 'brand.com' or 'https://brand.com'; reject anything that isn't
    a plain public-looking http(s) URL. Raises ValueError with a user message."""
    url = raw.strip()
    if not url:
        raise ValueError("Enter a website URL.")
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or "." not in host or host.endswith(".local"):
        raise ValueError("That doesn't look like a website URL. Try something like brand.com.")
    if host in ("localhost",) or re.match(r"^\d+\.\d+\.\d+\.\d+$", host):
        raise ValueError("Use a public brand website, not an IP address.")
    return url


def get_client_ip(request: Request) -> str:
    # Behind Render's proxy, request.client is the proxy; the visitor is the
    # first X-Forwarded-For entry. Spoofable, which is why the daily cap exists.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def public_job(job: dict) -> dict:
    return {k: v for k, v in job.items() if k != "run_dir"}


class CreateJobRequest(BaseModel):
    url: str


class VideoRequest(BaseModel):
    script_index: int  # 0-indexed
    avatar_id: Optional[str] = None
    voice_id: Optional[str] = None


def save_json(run_dir: str, name: str, data):
    with open(os.path.join(run_dir, name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def run_text_pipeline(job_id: str, url: str, ip: str):
    """scrape -> brand brief -> scripts, in a background thread so the request
    returns immediately. Each stage is saved under outputs/ like cli.py does."""
    job = jobs[job_id]
    run_dir = job["run_dir"]
    try:
        job["status"] = "scraping"
        site = scrape_site(url)
        save_json(run_dir, "scraped.json", site)
    except Exception as e:
        print(f"[job {job_id}] scrape error: {e!r}")
        fail_job(job, SITE_ERROR, job_limiter, ip)
        return

    try:
        job["status"] = "extracting_brand"
        brand_context = extract_brand_context(site["markdown"])
        job["brand_context"] = brand_context
        save_json(run_dir, "brand_context.json", brand_context)

        job["status"] = "generating_scripts"
        scripts = generate_scripts(brand_context)
        job["scripts"] = scripts["scripts"]
        save_json(run_dir, "scripts.json", scripts)

        job["status"] = "ready_for_video"
    except Exception as e:
        print(f"[job {job_id}] pipeline error: {e!r}")
        fail_job(job, SERVICE_ERROR, job_limiter, ip)


def fail_job(job: dict, message: str, limiter: UsageLimiter, ip: str):
    job["status"] = "error"
    job["error"] = message
    limiter.refund(ip)


def run_video_generation(job_id: str, script_index: int, avatar_id: str, voice_id: str, ip: str):
    global video_tripped
    job = jobs[job_id]
    try:
        job["status"] = "generating_video"
        script = job["scripts"][script_index]
        brand_context = job["brand_context"]
        video_url = generate_video(
            script["full_script"],
            avatar_id,
            voice_id,
            background_color=brand_context.get("brand_primary_color_hex"),
            emotion=brand_context.get("delivery_emotion"),
        )
        job["video_url"] = video_url
        job["status"] = "video_ready"
        with open(os.path.join(job["run_dir"], "video_url.txt"), "w") as f:
            f.write(video_url)
        save_json(job["run_dir"], "avatar_selection.json", job.get("avatar_selection", {}))
    except VideoUnavailableError as e:
        video_tripped = True
        print(f"[job {job_id}] video turned off, HeyGen account problem: {e!r}")
        fail_job(job, VIDEO_PAUSED_MESSAGE, video_limiter, ip)
    except Exception as e:
        print(f"[job {job_id}] video generation error: {e!r}")
        fail_job(job, VIDEO_ERROR, video_limiter, ip)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/config")
def get_config(request: Request):
    return {
        "video_enabled": video_available(),
        "video_paused_message": None if video_available() else VIDEO_PAUSED_MESSAGE,
        "runs_remaining": job_limiter.remaining(get_client_ip(request)),
    }


@app.post("/api/jobs")
def create_job(req: CreateJobRequest, request: Request):
    try:
        url = normalize_url(req.url)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    ip = get_client_ip(request)
    try:
        job_limiter.consume(ip)
    except LimitExceeded as e:
        raise HTTPException(status_code=429, detail=str(e))

    job_id = str(uuid.uuid4())
    run_dir = os.path.join(OUTPUTS_DIR, f"{slugify(url)}-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    os.makedirs(run_dir, exist_ok=True)

    jobs[job_id] = {
        "id": job_id,
        "url": url,
        "status": "queued",
        "created_at": datetime.now().isoformat(),
        "brand_context": None,
        "scripts": None,
        "video_url": None,
        "error": None,
        "run_dir": run_dir,
    }
    # A plain thread (not async) because the pipeline uses blocking HTTP calls.
    threading.Thread(target=run_text_pipeline, args=(job_id, url, ip), daemon=True).start()
    return {"job_id": job_id, "url": url}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found. The server may have restarted.")
    return public_job(job)


@app.post("/api/jobs/{job_id}/video")
def create_video(job_id: str, req: VideoRequest, request: Request):
    if not video_available():
        raise HTTPException(status_code=503, detail=VIDEO_PAUSED_MESSAGE)

    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found. The server may have restarted.")
    if job["status"] not in ("ready_for_video", "video_ready"):
        raise HTTPException(status_code=400, detail=f"Job not ready for video (status: {job['status']})")
    if not 0 <= req.script_index < len(job["scripts"] or []):
        raise HTTPException(status_code=422, detail="Invalid script_index")

    ip = get_client_ip(request)
    try:
        video_limiter.consume(ip)
    except LimitExceeded as e:
        raise HTTPException(status_code=429, detail=str(e))

    avatar_id, voice_id = req.avatar_id, req.voice_id
    if not avatar_id or not voice_id:
        picked = select_avatar(job["brand_context"])
        avatar_id, voice_id = picked["avatar_id"], picked["voice_id"]
        job["avatar_selection"] = picked
    else:
        job["avatar_selection"] = {"label": "manual", "avatar_id": avatar_id, "voice_id": voice_id}

    threading.Thread(
        target=run_video_generation,
        args=(job_id, req.script_index, avatar_id, voice_id, ip),
        daemon=True,
    ).start()
    return {"status": "video_generation_started"}
