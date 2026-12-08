"""
Stage 1: Scrape a website into clean markdown/text for brand extraction.

Run standalone to validate before wiring into the rest of the pipeline:
    python -m pipeline.scraper https://example.com
"""
import os
import sys
from firecrawl import Firecrawl


def scrape_site(url: str) -> dict:
    """
    Scrapes a URL and returns clean content plus basic metadata.
    Returns: {"url": str, "markdown": str, "title": str, "description": str}
    """
    api_key = os.environ.get("FIRECRAWL_API_KEY")
    if not api_key:
        raise RuntimeError("FIRECRAWL_API_KEY not set in environment")

    client = Firecrawl(api_key=api_key)

    doc = client.scrape(
        url,
        formats=["markdown"],
        only_main_content=True,
        exclude_tags=["nav", "footer", "header"],
    )

    # The v2 SDK returns a typed Document object, not a dict.
    # metadata may itself be an object or a dict depending on SDK version,
    # so handle both to stay robust.
    markdown = getattr(doc, "markdown", None) or ""
    metadata = getattr(doc, "metadata", None) or {}

    if isinstance(metadata, dict):
        title = metadata.get("title", "")
        description = metadata.get("description", "")
    else:
        title = getattr(metadata, "title", "") or ""
        description = getattr(metadata, "description", "") or ""

    if not markdown or len(markdown.strip()) < 100:
        raise ValueError(
            f"Scrape returned too little content ({len(markdown)} chars) "
            f"for {url}. Site may require JS rendering or block scrapers."
        )

    return {
        "url": url,
        "markdown": markdown,
        "title": title,
        "description": description,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m pipeline.scraper <url>")
        sys.exit(1)

    from dotenv import load_dotenv
    load_dotenv()

    data = scrape_site(sys.argv[1])
    print(f"Title: {data['title']}")
    print(f"Description: {data['description']}")
    print(f"Content length: {len(data['markdown'])} chars")
    print("---")
    print(data["markdown"][:1500])    