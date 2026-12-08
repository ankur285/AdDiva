"""
Generate a video from an already-completed pipeline run.

Decoupled from cli.py on purpose: this never re-scrapes or re-generates
scripts, so choosing a script and testing avatars costs zero extra
Claude/Firecrawl tokens - only HeyGen credits when you actually run it.

Usage:
    python video_only.py --latest
    python video_only.py outputs/www-glossier-com-en-in-20260813-015244
    python video_only.py --latest --script-index 2
    python video_only.py --latest --avatar-id abc123 --voice-id xyz789
"""
import argparse
import glob
import json
import os

from dotenv import load_dotenv

from pipeline.video_generator import generate_video
from pipeline.avatar_selector import select_avatar

load_dotenv()


def find_latest_run() -> str:
    runs = sorted(glob.glob("outputs/*"), key=os.path.getmtime, reverse=True)
    if not runs:
        raise RuntimeError("No runs found in outputs/. Run cli.py first.")
    return runs[0]


def choose_script(scripts: list, script_index: int = None) -> dict:
    if script_index is not None:
        return scripts[script_index - 1]

    print("\nAvailable scripts:\n")
    for i, s in enumerate(scripts, start=1):
        print(f"[{i}] {s.get('archetype', 'n/a')} - {s['angle']}")
        print(f"    {s['full_script']}\n")

    choice = input(f"Which script? (1-{len(scripts)}): ").strip()
    return scripts[int(choice) - 1]


def main():
    parser = argparse.ArgumentParser(description="Generate video from a saved pipeline run")
    parser.add_argument("run_dir", nargs="?", help="Path to a run folder under outputs/")
    parser.add_argument("--latest", action="store_true", help="Use the most recent run automatically")
    parser.add_argument("--script-index", type=int, help="Skip the prompt, use script N (1-indexed)")
    parser.add_argument("--avatar-id", help="Override auto-selected avatar")
    parser.add_argument("--voice-id", help="Override auto-selected voice")
    args = parser.parse_args()

    run_dir = find_latest_run() if args.latest else args.run_dir
    if not run_dir:
        parser.error("Provide a run_dir or use --latest")

    with open(f"{run_dir}/brand_context.json") as f:
        brand_context = json.load(f)
    with open(f"{run_dir}/scripts.json") as f:
        scripts = json.load(f)["scripts"]

    print(f"Using run: {run_dir}")
    print(f"Brand: {brand_context.get('product_name')}")

    chosen_script = choose_script(scripts, args.script_index)

    if args.avatar_id and args.voice_id:
        avatar_id, voice_id = args.avatar_id, args.voice_id
        print(f"\nUsing manually specified avatar/voice")
    else:
        picked = select_avatar(brand_context)
        avatar_id, voice_id = picked["avatar_id"], picked["voice_id"]
        print(f"\nAuto-selected avatar: {picked['label']} (matched tags: {picked['tags']})")

    print(f"Generating video for: {chosen_script['angle']}")

    video_url = generate_video(
        chosen_script["full_script"],
        avatar_id,
        voice_id,
        background_color=brand_context.get("brand_primary_color_hex"),
        emotion=brand_context.get("delivery_emotion"),
    )

    with open(f"{run_dir}/video_url.txt", "w") as f:
        f.write(video_url)

    print(f"\nDone. Video: {video_url}")


if __name__ == "__main__":
    main()