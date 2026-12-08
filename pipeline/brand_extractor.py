"""
Stage 2: Turn scraped site content into structured brand context.

This is the highest-leverage prompt in the whole pipeline - iterate here
before moving on. Run standalone:
    python -m pipeline.brand_extractor https://example.com
"""
import json
import os
import sys
import anthropic

EXTRACTION_PROMPT = """You are a senior performance marketer analyzing a website
to prep for writing UGC-style ad scripts. Read the site content below and
extract a structured brand brief.

Be specific and concrete - avoid generic marketing-speak. If something isn't
clear from the content, make your best inference and note lower confidence,
don't leave fields empty.

Return ONLY valid JSON, no markdown fences, no preamble, matching this shape:

{
  "product_name": "string",
  "one_line_pitch": "string - what it does, in plain language",
  "target_audience": "string - who this is for, be specific about persona",
  "primary_pain_point": "string - the core problem this solves",
  "key_benefits": ["string", "string", "string"],
  "tone_of_voice": "string - e.g. playful, clinical, aspirational, no-nonsense",
  "proof_points": ["string - stats, testimonials, credibility markers found on site"],
  "call_to_action": "string - what the site wants visitors to do",
  "category": "string - e.g. SaaS, e-commerce, mobile app, service",
  "brand_primary_color_hex": "string - best-guess dominant brand color as a hex code, e.g. #FF6B6B, based on described visuals, buttons, or accents mentioned/inferable from the content. If truly unknown, use #FFFFFF",
  "delivery_emotion": "string - one of: friendly, excited, serious, soothing. Pick whichever best matches tone_of_voice"
}

Website content:
---
{content}
---
"""


def extract_brand_context(site_content: str) -> dict:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set in environment")

    client = anthropic.Anthropic(api_key=api_key)

    # Trim very long pages to keep extraction focused on above-the-fold content
    trimmed = site_content[:8000]

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[
            {"role": "user", "content": EXTRACTION_PROMPT.replace("{content}", trimmed)}
        ],
    )

    text = response.content[0].text.strip()
    # Defensive: strip markdown fences if the model adds them anyway
    text = text.replace("```json", "").replace("```", "").strip()

    return json.loads(text)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m pipeline.brand_extractor <url>")
        sys.exit(1)

    from dotenv import load_dotenv
    load_dotenv()

    from pipeline.scraper import scrape_site

    site = scrape_site(sys.argv[1])
    brand_context = extract_brand_context(site["markdown"])
    print(json.dumps(brand_context, indent=2))