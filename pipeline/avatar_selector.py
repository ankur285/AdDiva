"""
Selects an avatar/voice pair from a curated library based on brand context.

Deliberately NOT an LLM call - this is free, instant keyword matching.
Add more avatars to config/avatars.json as you find good ones; the more
tags you add per avatar, the better the matching gets.
"""
import json
import os

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "config", "avatars.json")


def load_avatar_library() -> list:
    with open(CONFIG_PATH) as f:
        return json.load(f)["avatars"]


def select_avatar(brand_context: dict) -> dict:
    """
    Scores each avatar in the library against brand_context signals
    (category, tone_of_voice, target_audience) and returns the best match.
    Falls back to the first avatar in the library if nothing scores > 0.
    """
    avatars = load_avatar_library()

    signal_text = " ".join([
        brand_context.get("category", ""),
        brand_context.get("tone_of_voice", ""),
        brand_context.get("target_audience", ""),
    ]).lower()

    best = avatars[0]
    best_score = -1

    for avatar in avatars:
        score = sum(1 for tag in avatar["tags"] if tag.lower() in signal_text)
        if score > best_score:
            best_score = score
            best = avatar

    return best


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python -m pipeline.avatar_selector <path_to_brand_context.json>")
        sys.exit(1)

    with open(sys.argv[1]) as f:
        brand_context = json.load(f)

    chosen = select_avatar(brand_context)
    print(f"Selected: {chosen['label']}")
    print(f"  avatar_id: {chosen['avatar_id']}")
    print(f"  voice_id: {chosen['voice_id']}")
    print(f"  matched tags: {chosen['tags']}")