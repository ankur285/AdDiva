"""
End-to-end pipeline: website URL -> brand context -> ad scripts -> AI UGC video.

Usage:
    python cli.py https://example.com
    python cli.py https://example.com --skip-video
    python cli.py https://example.com --avatar-id abc123 --voice-id xyz789

Brand color and delivery emotion are pulled automatically from brand_context
and passed to HeyGen - no extra flags needed for that part.

Each run writes its intermediate artifacts to outputs/<slug>/ so you can
inspect every stage without re-running earlier (paid) steps.
"""
import argparse
import json
import os
import re
from datetime import datetime

from dotenv import load_dotenv

from pipeline.scraper import scrape_site
from pipeline.brand_extractor import extract_brand_context
from pipeline.script_generator import generate_scripts
from pipeline.video_generator import generate_video

load_dotenv()


def slugify(url: str) -> str:
    slug = re.sub(r"https?://", "", url)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", slug).strip("-")
    return slug[:50]


def run_pipeline(url: str, skip_video: bool, avatar_id: str = None, voice_id: str = None):
    slug = slugify(url)
    run_dir = f"outputs/{slug}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    os.makedirs(run_dir, exist_ok=True)

    print(f"\n=== [1/4] Scraping {url} ===")
    site = scrape_site(url)
    with open(f"{run_dir}/scraped.json", "w") as f:
        json.dump(site, f, indent=2)
    print(f"Scraped {len(site['markdown'])} chars. Saved to {run_dir}/scraped.json")

    print(f"\n=== [2/4] Extracting brand context ===")
    brand_context = extract_brand_context(site["markdown"])
    with open(f"{run_dir}/brand_context.json", "w") as f:
        json.dump(brand_context, f, indent=2)
    print(json.dumps(brand_context, indent=2))

    print(f"\n=== [3/4] Generating ad scripts ===")
    scripts = generate_scripts(brand_context)
    with open(f"{run_dir}/scripts.json", "w") as f:
        json.dump(scripts, f, indent=2)
    for s in scripts["scripts"]:
        print(f"\n--- Archetype: {s.get('archetype', 'n/a')} | Angle: {s['angle']} ---")
        print(s["full_script"])

    if skip_video:
        print(f"\n=== [4/4] Skipping video generation (--skip-video) ===")
        print(f"\nDone. Review scripts at {run_dir}/scripts.json before spending on video.")
        return

    if not avatar_id or not voice_id:
        print("\nNo --avatar-id/--voice-id provided, skipping video generation.")
        print(f"Done. Review scripts at {run_dir}/scripts.json")
        return

    print(f"\n=== [4/4] Generating video for first script variant ===")
    chosen_script = scripts["scripts"][0]["full_script"]

    brand_color = brand_context.get("brand_primary_color_hex")
    emotion = brand_context.get("delivery_emotion")

    video_url = generate_video(
        chosen_script, avatar_id, voice_id,
        background_color=brand_color, emotion=emotion,
    )
    with open(f"{run_dir}/video_url.txt", "w") as f:
        f.write(video_url)
    print(f"\nDone. Video: {video_url}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="URL -> AI UGC ad pipeline")
    parser.add_argument("url", help="Website URL to generate an ad for")
    parser.add_argument("--skip-video", action="store_true", help="Stop after script generation (no API cost for video)")
    parser.add_argument("--avatar-id", help="HeyGen avatar ID to use")
    parser.add_argument("--voice-id", help="HeyGen voice ID to use")
    args = parser.parse_args()

    run_pipeline(args.url, args.skip_video, args.avatar_id, args.voice_id)