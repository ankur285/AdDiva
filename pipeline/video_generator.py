"""
Stage 4: Generate a talking-avatar video from a script via HeyGen's v3 API.

IMPORTANT: HeyGen fully migrated from v2 (POST /v2/video/generate, nested
video_inputs payload) to v3 (POST /v3/videos, flat payload) sometime before
Aug 2026. This file targets v3. If you hit 404s again in the future, HeyGen's
API has likely moved again - check https://developers.heygen.com/llms.txt
before assuming it's your code.

Note: v3's voice_settings has no "emotion" field (that was a v2-only
feature). We approximate emotion via speed/pitch nudges instead - a rough
stand-in, not a real replacement. If HeyGen adds emotion back to v3, prefer
that over this heuristic.

Run standalone:
    python -m pipeline.video_generator "Your script" <avatar_id> <voice_id>
    python -m pipeline.video_generator "Your script" <avatar_id> <voice_id> --color "#FF6B6B" --emotion friendly
"""
import argparse
import os
import sys
import time
import requests

HEYGEN_BASE = "https://api.heygen.com"


class VideoUnavailableError(RuntimeError):
    """The HeyGen account can't render right now (no credit, plan paused, key
    revoked). Unlike a one-off render failure, retrying won't help."""


# Markers HeyGen uses for billing/plan problems, in failure codes and error bodies.
_ACCOUNT_PROBLEM_MARKERS = ("CREDIT", "PAYMENT", "QUOTA", "INSUFFICIENT", "PLAN")


def _is_account_problem(text: str) -> bool:
    upper = (text or "").upper()
    return any(m in upper for m in _ACCOUNT_PROBLEM_MARKERS)

# v3 has no emotion field. This maps our brand_context emotions to
# speed/pitch nudges as a rough approximation until/unless HeyGen exposes
# real emotion control on v3.
EMOTION_TO_VOICE_SETTINGS = {
    "friendly": {"speed": 1.0, "pitch": 5},
    "excited": {"speed": 1.15, "pitch": 15},
    "serious": {"speed": 0.95, "pitch": -5},
    "soothing": {"speed": 0.9, "pitch": -10},
}


def generate_video(
    script_text: str,
    avatar_id: str,
    voice_id: str,
    background_color: str = None,
    emotion: str = None,
    poll_interval: int = 10,
) -> str:
    """
    Kicks off video generation, polls until done, returns the video URL.
    """
    api_key = os.environ.get("HEYGEN_API_KEY")
    if not api_key:
        raise RuntimeError("HEYGEN_API_KEY not set in environment")

    headers = {"x-api-key": api_key, "Content-Type": "application/json"}

    payload = {
        "type": "avatar",
        "avatar_id": avatar_id,
        "script": script_text,
        "voice_id": voice_id,
        "aspect_ratio": "9:16",
        # Fill the vertical frame. Without this, HeyGen letterboxes landscape
        # looks (a thin strip with the background colour above and below).
        "fit": "cover",
        "resolution": "1080p",
    }

    if background_color:
        payload["background"] = {"type": "color", "value": background_color}

    voice_settings = {}
    if emotion and emotion.lower() in EMOTION_TO_VOICE_SETTINGS:
        voice_settings.update(EMOTION_TO_VOICE_SETTINGS[emotion.lower()])
    if voice_settings:
        payload["voice_settings"] = voice_settings

    resp = requests.post(f"{HEYGEN_BASE}/v3/videos", json=payload, headers=headers)
    if not resp.ok:
        print(f"HeyGen error {resp.status_code}: {resp.text}")
        if resp.status_code in (401, 402, 403) or _is_account_problem(resp.text):
            raise VideoUnavailableError(f"HeyGen account can't render: {resp.status_code} {resp.text[:200]}")
    resp.raise_for_status()
    video_id = resp.json()["data"]["video_id"]

    print(f"Video generation started: {video_id}")
    if background_color:
        print(f"  background color: {background_color}")
    if emotion:
        print(f"  emotion (approximated via speed/pitch): {emotion}")

    while True:
        status_resp = requests.get(
            f"{HEYGEN_BASE}/v3/videos/{video_id}",
            headers=headers,
        )
        status_resp.raise_for_status()
        status_data = status_resp.json()["data"]
        status = status_data["status"]

        if status == "completed":
            return status_data["video_url"]
        if status == "failed":
            # v3 reports failure_code / failure_message; older replies used "error".
            code = status_data.get("failure_code") or ""
            reason = status_data.get("failure_message") or status_data.get("error")
            if _is_account_problem(code):
                raise VideoUnavailableError(f"HeyGen account can't render: {code} {reason}")
            raise RuntimeError(f"Video generation failed: {code} {reason}")

        print(f"  status: {status}, waiting {poll_interval}s...")
        time.sleep(poll_interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a HeyGen avatar video (v3 API)")
    parser.add_argument("script", help="Script text for the avatar to speak")
    parser.add_argument("avatar_id")
    parser.add_argument("voice_id")
    parser.add_argument("--color", help="Hex background color, e.g. #FF6B6B", default=None)
    parser.add_argument("--emotion", help="friendly, excited, serious, or soothing", default=None)
    args = parser.parse_args()

    from dotenv import load_dotenv
    load_dotenv()

    url = generate_video(args.script, args.avatar_id, args.voice_id, args.color, args.emotion)
    print(f"Video ready: {url}")