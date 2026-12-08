"""
Stage 3: Generate UGC-style ad scripts from brand context.

Few-shot examples below are built from 5 proven UGC ad archetypes (Skeptic
Convert, Cost Breakdown, Honest Try-On, Before-and-After, Authority Rec).
Each demonstrates a distinct psychological mechanism, not just a surface
pattern - that's what the model actually learns from.

Run standalone:
    python -m pipeline.script_generator <brand_context.json>
"""
import json
import os
import sys
import anthropic

FEW_SHOT_EXAMPLES = """
Archetype: The Skeptic Convert
Mechanism: Opening with doubt makes the eventual endorsement feel earned, not paid-for.
Hook: "My trainer told me recovery supplements were a waste of money. Then I showed him this."
Body: "I was skeptical too, but three weeks in, my soreness after leg day just... stopped being a two-day thing. He asked what I was taking. That's when I knew it wasn't placebo."
CTA: "Ask me anything in the comments - link's below if you want to try it yourself."

Archetype: The Cost Breakdown
Mechanism: Price transparency reframes the ad as useful information, not a pitch.
Hook: "My entire skincare routine costs me $34 a month. Let me break it down."
Body: "Cleanser, nine dollars. Serum, eighteen. Moisturizer, seven. That's it - no ten-step routine, no $80 serums. This has been my whole routine for eight months."
CTA: "Everything's linked below if you want the exact list."

Archetype: The Honest Try-On
Mechanism: Naming a specific, relatable concern signals a real test, not a script.
Hook: "I'm size 14 and I ordered the leggings everyone's talking about. Let's see if they actually work on real bodies."
Body: "Okay, the waistband doesn't roll, which never happens for me. Squat test - no see-through. One con: they run a little long, so hem them if you're under 5'4"."
CTA: "If you've been on the fence because of sizing, this might be the one - linked below."

Archetype: The Before-and-After
Mechanism: Visible contrast gives the viewer a reason to want the result, minimal narration needed.
Hook: "If your desk looks like this, you need to see this." (show cluttered desk)
Body: "Fifteen minutes, one drawer organizer, and I actually know where my cables are now."
CTA: "It's linked below, took me fifteen minutes to fix this."

Archetype: The Authority Recommendation
Mechanism: Combines credible expertise with real education, delivering value even to non-buyers.
Hook: "I'm a physical therapist and this is the one recovery tool I actually recommend to patients."
Body: "Most people buy the wrong pressure level and give up in a week. This one has adjustable intensity, which is the actual thing that matters - not the brand name on the box."
CTA: "This is the one I tell people to get - link's below if you want to skip the guesswork."
"""

QUALITY_PATTERNS = """
Patterns that separate high-performing UGC ads from generic ad copy:
1. Specificity beats generality - concrete details ("cleared up in 6 weeks") beat vague claims ("great results")
2. Honesty is the hook - admitting a flaw or opening with skepticism outperforms pure enthusiasm
3. The product appears early - within the first few seconds, not after a long intro
4. One product, one message - commit to a single angle rather than stacking value props
5. CTA tone matches body tone - a casual, friend-recommendation body needs a casual CTA, not a hard sell
"""

SCRIPT_PROMPT = """You are writing a UGC-style talking-head ad script for social
media (TikTok/Reels/Shorts format, 20-30 seconds spoken).

Structure: Hook (first line, must stop the scroll) -> Body (problem, then
product as the solution, in a first-person testimonial voice) -> CTA (soft,
conversational, not salesy).

{examples}

{patterns}

Brand context for this ad:
{brand_json}

Choose 3 DIFFERENT archetypes from the examples above that best fit this
specific product and audience, and write one script per archetype. Note: not
every archetype fits every product - a fitness supplement suits "Skeptic
Convert" or "Before-and-After," while enterprise software rarely suits
"Honest Try-On." Pick the archetypes that make sense here, and adapt the
mechanism (not the literal wording) to this brand.

Return ONLY valid JSON, no markdown fences:

{{
  "scripts": [
    {{"archetype": "string - which archetype this uses", "angle": "string - short label for the specific angle", "hook": "string", "body": "string", "cta": "string", "full_script": "string - hook+body+cta combined as it would be spoken"}},
    ...
  ]
}}
"""


def generate_scripts(brand_context: dict) -> dict:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set in environment")

    client = anthropic.Anthropic(api_key=api_key)

    prompt = SCRIPT_PROMPT.format(
        examples=FEW_SHOT_EXAMPLES,
        patterns=QUALITY_PATTERNS,
        brand_json=json.dumps(brand_context, indent=2),
    )

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text.strip()
    text = text.replace("```json", "").replace("```", "").strip()

    return json.loads(text)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m pipeline.script_generator <path_to_brand_context.json>")
        sys.exit(1)

    from dotenv import load_dotenv
    load_dotenv()

    with open(sys.argv[1]) as f:
        brand_context = json.load(f)

    scripts = generate_scripts(brand_context)
    print(json.dumps(scripts, indent=2))