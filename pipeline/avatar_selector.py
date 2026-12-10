"""
Selects an avatar/voice pair from a curated library based on brand context.

Deliberately NOT an LLM call - this is free, instant keyword matching.
Add more avatars to config/avatars.json as you find good ones; the more
tags you add per avatar, the better the matching gets.

How it scores:
- Tags match whole words in the brief (category, audience, pitch, benefits,
  tone, product name), plurals included. "app" no longer matches "apparel".
- If the audience names a gender ("Indian men aged 18-30", "Women aged
  18-35"), only avatars of that gender are considered.
- Ties go to whichever avatar comes first in the config file.
"""
import json
import os
import re

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "config", "avatars.json")

MALE_WORDS = r"\b(men|man|male|males|guys|boys|him|his|dads?|fathers?)\b"
FEMALE_WORDS = r"\b(women|woman|female|females|girls|ladies|her|moms?|mothers?)\b"


def load_avatar_library() -> list:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)["avatars"]


def brand_signal_text(brand_context: dict) -> str:
    parts = [
        brand_context.get("category", ""),
        brand_context.get("target_audience", ""),
        brand_context.get("one_line_pitch", ""),
        brand_context.get("tone_of_voice", ""),
        brand_context.get("product_name", ""),
        " ".join(brand_context.get("key_benefits") or []),
    ]
    return " ".join(p for p in parts if isinstance(p, str)).lower()


def audience_gender(brand_context: dict):
    """'male', 'female', or None when the audience names neither or both."""
    audience = (brand_context.get("target_audience") or "").lower()
    male = re.search(MALE_WORDS, audience) is not None
    female = re.search(FEMALE_WORDS, audience) is not None
    if male == female:
        return None
    return "male" if male else "female"


def tag_matches(tag: str, text: str) -> bool:
    return re.search(rf"\b{re.escape(tag.lower())}(s|es)?\b", text) is not None


def score_avatar(avatar: dict, text: str) -> int:
    return sum(1 for tag in avatar["tags"] if tag_matches(tag, text))


def select_avatar(brand_context: dict) -> dict:
    """
    Returns the best-scoring avatar for this brand. Falls back to the first
    avatar of the right gender (or the first in the library) if nothing matches.
    """
    avatars = load_avatar_library()
    gender = audience_gender(brand_context)
    candidates = [a for a in avatars if a.get("gender") == gender] if gender else avatars
    if not candidates:
        candidates = avatars

    text = brand_signal_text(brand_context)
    best, best_score = candidates[0], -1
    for avatar in candidates:
        score = score_avatar(avatar, text)
        if score > best_score:
            best, best_score = avatar, score
    return best


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python -m pipeline.avatar_selector <path_to_brand_context.json>")
        sys.exit(1)

    with open(sys.argv[1], encoding="utf-8") as f:
        brand_context = json.load(f)

    chosen = select_avatar(brand_context)
    text = brand_signal_text(brand_context)
    print(f"Selected: {chosen['label']}")
    print(f"  avatar_id: {chosen['avatar_id']}")
    print(f"  voice_id: {chosen['voice_id']}")
    print(f"  matched tags: {[t for t in chosen['tags'] if tag_matches(t, text)]}")
