"""
Copy hand-picked pipeline runs from outputs/ into frontend/public/examples/
so the site can show real outputs without spending anything per visit.

Usage (from project root):
    python scripts/build_examples.py

Edit EXAMPLE_RUNS to change which runs are featured. outputs/ is gitignored;
the generated JSON in frontend/public/examples/ is committed.
"""
import json
import os
import re
import sys

EXAMPLE_RUNS = [
    "bluetokaicoffee-com-20260813-155126",
    "www-boat-lifestyle-com-20260817-153011",
    "www-rhodeskin-com-20260813-154840",
    "drinkpoppi-com-20260813-151412",
    "nothing-tech-20260813-152120",
    "www-sprinklr-com-20260813-151705",
    "www-snitch-co-in-20260813-152423",
]

# Optional rendered videos: run -> index (0-based) of the script it was made from.
# The mp4 must sit at frontend/public/videos/<slug>.mp4; runs without one are skipped.
VIDEO_SCRIPTS = {
    "www-snitch-co-in-20260813-152423": 0,
    "www-boat-lifestyle-com-20260817-153011": 0,
    "bluetokaicoffee-com-20260813-155126": 2,
    "www-rhodeskin-com-20260813-154840": 2,
    "nothing-tech-20260813-152120": 2,
}

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT_DIR = os.path.join(ROOT, "frontend", "public", "examples")
VIDEO_DIR = os.path.join(ROOT, "frontend", "public", "videos")


def load(run: str, name: str):
    with open(os.path.join(ROOT, "outputs", run, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    index = []
    for run in EXAMPLE_RUNS:
        try:
            brand = load(run, "brand_context.json")
            scripts = load(run, "scripts.json")["scripts"]
            url = load(run, "scraped.json")["url"]
        except FileNotFoundError as e:
            sys.exit(f"Missing file for run {run}: {e}")
        slug = re.sub(r"-\d{8}-\d{6}$", "", run)
        example = {"slug": slug, "url": url, "brand_context": brand, "scripts": scripts}
        video = None
        if run in VIDEO_SCRIPTS and os.path.exists(os.path.join(VIDEO_DIR, f"{slug}.mp4")):
            video = {"src": f"/videos/{slug}.mp4", "script_index": VIDEO_SCRIPTS[run]}
            example["video"] = video
        with open(os.path.join(OUT_DIR, f"{slug}.json"), "w", encoding="utf-8") as f:
            json.dump(example, f, indent=2, ensure_ascii=False)
        index.append({
            "slug": slug,
            "name": brand.get("product_name", slug),
            "url": url,
            "category": brand.get("category", ""),
            "pitch": brand.get("one_line_pitch", ""),
            "color": brand.get("brand_primary_color_hex"),
            "has_video": video is not None,
        })
        print(f"wrote {slug}.json")
    with open(os.path.join(OUT_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
    print(f"wrote index.json ({len(index)} examples)")


if __name__ == "__main__":
    main()
