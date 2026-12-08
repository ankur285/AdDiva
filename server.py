"""
FastAPI backend wrapping the ad-agent pipeline for the Next.js UI.

Run with: uvicorn server:app --reload --port 8000
(run this from the project root, same folder as cli.py, so the pipeline
package and .env are found the same way they already are)

Uses an in-memory job store - fine for a local personal tool used by one
person at a time. Jobs disappear if the server restarts; that's expected,
not a bug, for an MVP like this.
"""
import uuid
import threading
import os
import re
import json
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from pipeline.scraper import scrape_site
from pipeline.brand_extractor import extract_brand_context
from pipeline.script_generator import generate_scripts
from pipeline.video_generator import generate_video
from pipeline.avatar_selector import select_avatar

load_dotenv()

app = FastAPI()


def slugify(url: str) -> str:
    slug = re.sub(r"https?://", "", url)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", slug).strip("-")
    return slug[:50]

# Simple per-visitor limits so a shared link can't quietly burn through
# paid API credits. In-memory only - resets on server restart, which is
# fine for a personal demo, not something built for real abuse resistance.
MAX_JOBS_PER_IP = 3
MAX_VIDEOS_PER_IP = 3
ip_usage: dict = {}


def get_client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def check_and_increment(ip: str, key: str, limit: int):
    usage = ip_usage.setdefault(ip, {"jobs": 0, "videos": 0})
    if usage[key] >= limit:
        raise HTTPException(
            status_code=429,
            detail=f"You've reached the demo limit ({limit} {key} per visitor).",
        )
    usage[key] += 1

# Single friendly error message shown for any failure - website scraping
# issues, HeyGen credits running out, or anything else. Real details still
# print to your terminal for debugging.
FRIENDLY_ERROR = "Oops! We've run into an issue on our end. Please try again shortly, or reach out to support if the problem continues."

# Next.js dev server runs on localhost:3000 by default - this lets your
# frontend actually call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# job_id -> job state. This dict IS the database, such as it is.
jobs: dict = {}


class CreateJobRequest(BaseModel):
    url: str


class VideoRequest(BaseModel):
    script_index: int  # 0-indexed
    avatar_id: Optional[str] = None
    voice_id: Optional[str] = None


def run_text_pipeline(job_id: str, url: str):
    """Runs scrape -> brand extract -> scripts in a background thread so
    the HTTP request that kicked this off can return immediately.
    Also writes each stage to disk under outputs/, mirroring cli.py, so
    you can debug web-generated jobs the same way as CLI runs."""
    run_dir = jobs[job_id]["run_dir"]
    try:
        jobs[job_id]["status"] = "scraping"
        site = scrape_site(url)
        with open(f"{run_dir}/scraped.json", "w") as f:
            json.dump(site, f, indent=2)

        jobs[job_id]["status"] = "extracting_brand"
        brand_context = extract_brand_context(site["markdown"])
        jobs[job_id]["brand_context"] = brand_context
        with open(f"{run_dir}/brand_context.json", "w") as f:
            json.dump(brand_context, f, indent=2)

        jobs[job_id]["status"] = "generating_scripts"
        scripts = generate_scripts(brand_context)
        jobs[job_id]["scripts"] = scripts["scripts"]
        with open(f"{run_dir}/scripts.json", "w") as f:
            json.dump(scripts, f, indent=2)

        jobs[job_id]["status"] = "ready_for_video"
    except Exception as e:
        print(f"[job {job_id}] pipeline error: {e}")  # full detail stays in your terminal
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = FRIENDLY_ERROR


def run_video_generation(job_id: str, script_index: int, avatar_id: str, voice_id: str):
    run_dir = jobs[job_id]["run_dir"]
    try:
        jobs[job_id]["status"] = "generating_video"
        job = jobs[job_id]
        script = job["scripts"][script_index]
        brand_context = job["brand_context"]

        video_url = generate_video(
            script["full_script"],
            avatar_id,
            voice_id,
            background_color=brand_context.get("brand_primary_color_hex"),
            emotion=brand_context.get("delivery_emotion"),
        )
        jobs[job_id]["video_url"] = video_url
        jobs[job_id]["status"] = "video_ready"
        with open(f"{run_dir}/video_url.txt", "w") as f:
            f.write(video_url)
        with open(f"{run_dir}/avatar_selection.json", "w") as f:
            json.dump(job.get("avatar_selection", {}), f, indent=2)
    except Exception as e:
        print(f"[job {job_id}] video generation error: {e}")  # full detail stays in your terminal
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = FRIENDLY_ERROR


@app.post("/api/jobs")
def create_job(req: CreateJobRequest, request: Request):
    check_and_increment(get_client_ip(request), "jobs", MAX_JOBS_PER_IP)

    job_id = str(uuid.uuid4())
    slug = slugify(req.url)
    run_dir = f"outputs/{slug}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    os.makedirs(run_dir, exist_ok=True)

    jobs[job_id] = {
        "id": job_id,
        "url": req.url,
        "status": "queued",
        "created_at": datetime.now().isoformat(),
        "brand_context": None,
        "scripts": None,
        "video_url": None,
        "error": None,
        "run_dir": run_dir,
    }
    # Runs in a background thread (not async) because the pipeline
    # functions use blocking requests calls, not async ones.
    threading.Thread(target=run_text_pipeline, args=(job_id, req.url)).start()
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.post("/api/jobs/{job_id}/video")
def create_video(job_id: str, req: VideoRequest, request: Request):
    check_and_increment(get_client_ip(request), "videos", MAX_VIDEOS_PER_IP)

    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] not in ("ready_for_video", "video_ready"):
        raise HTTPException(
            status_code=400,
            detail=f"Job not ready for video generation (status: {job['status']})",
        )

    avatar_id, voice_id = req.avatar_id, req.voice_id
    if not avatar_id or not voice_id:
        picked = select_avatar(job["brand_context"])
        avatar_id, voice_id = picked["avatar_id"], picked["voice_id"]
        print(f"[job {job_id}] auto-selected avatar: {picked['label']} (matched tags: {picked['tags']})")
        job["avatar_selection"] = picked
    else:
        print(f"[job {job_id}] using manually specified avatar_id={avatar_id} voice_id={voice_id}")
        job["avatar_selection"] = {"label": "manual", "avatar_id": avatar_id, "voice_id": voice_id}

    threading.Thread(
        target=run_video_generation,
        args=(job_id, req.script_index, avatar_id, voice_id),
    ).start()
    return {"status": "video_generation_started"}