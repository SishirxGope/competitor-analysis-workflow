"""
Scrape a competitor's website for messaging, positioning, and pricing signals.

Run: python tools/scrape_website.py --competitor <slug>

Reads .tmp/competitors_approved.json, finds the competitor by slug,
scrapes their homepage + pricing + about pages, and saves results to
.tmp/scraped/{slug}/website.json
"""

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from tools.utils import (
    TMP_PATH,
    fetch_page,
    get_scraped_path,
    load_json,
    save_json,
)


try:
    from bs4 import BeautifulSoup
except ImportError:
    print("[ERROR] beautifulsoup4 not installed. Run: pip install beautifulsoup4")
    sys.exit(1)


# --------------------------------------------------------------------------- #
# Page parsing
# --------------------------------------------------------------------------- #

CTA_PATTERNS = re.compile(
    r"\b(try|start|get started|free trial|book|demo|sign up|join|request)\b",
    re.IGNORECASE,
)


def parse_page(html: str, url: str) -> dict:
    """Extract structured content from an HTML page."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove noise
    for tag in soup(["script", "style", "noscript", "iframe", "svg"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    meta_desc = ""
    meta = soup.find("meta", attrs={"name": "description"})
    if meta:
        meta_desc = meta.get("content", "").strip()

    h1s = [t.get_text(strip=True) for t in soup.find_all("h1")][:5]
    h2s = [t.get_text(strip=True) for t in soup.find_all("h2")][:10]
    h3s = [t.get_text(strip=True) for t in soup.find_all("h3")][:10]

    # CTA buttons and links
    cta_buttons = []
    for tag in soup.find_all(["button", "a"]):
        text = tag.get_text(strip=True)
        if text and CTA_PATTERNS.search(text) and len(text) < 60:
            if text not in cta_buttons:
                cta_buttons.append(text)
    cta_buttons = cta_buttons[:8]

    # Nav links (top-level navigation)
    nav_links = []
    nav = soup.find("nav") or soup.find(attrs={"role": "navigation"})
    if nav:
        nav_links = [a.get_text(strip=True) for a in nav.find_all("a") if a.get_text(strip=True)][:12]

    # Hero / above-fold text: first large paragraph near top of body
    hero_text = ""
    body = soup.body
    if body:
        for tag in body.find_all(["p", "h1", "h2", "div"], limit=30):
            text = tag.get_text(strip=True)
            if len(text) > 80:
                hero_text = text[:400]
                break

    # Pricing signals (if on pricing page)
    pricing_keywords = ["per month", "per user", "$/mo", "billed", "plan", "free", "enterprise", "starter", "pro"]
    pricing_text_blocks = []
    full_text = soup.get_text(" ", strip=True)
    if any(kw in full_text.lower() for kw in pricing_keywords):
        # Extract sentences containing pricing signals
        sentences = re.split(r"[.\n]", full_text)
        for sent in sentences:
            if any(kw in sent.lower() for kw in pricing_keywords) and len(sent) > 10:
                pricing_text_blocks.append(sent.strip()[:200])
        pricing_text_blocks = pricing_text_blocks[:15]

    return {
        "url": url,
        "title": title,
        "meta_description": meta_desc,
        "h1": h1s,
        "h2": h2s,
        "h3": h3s,
        "hero_text": hero_text,
        "cta_buttons": cta_buttons,
        "nav_links": nav_links,
        "pricing_signals": pricing_text_blocks,
    }


# --------------------------------------------------------------------------- #
# Multi-page scraper
# --------------------------------------------------------------------------- #

PAGE_SLUGS = {
    "homepage": [""],
    "pricing":  ["/pricing", "/plans", "/price", "/pricing-plans"],
    "about":    ["/about", "/about-us", "/company", "/who-we-are"],
    "features": ["/features", "/product", "/solutions", "/platform"],
}


def scrape_competitor(base_url: str, slug: str) -> dict:
    """
    Scrape multiple pages for a competitor. Returns structured dict.
    """
    base_url = base_url.rstrip("/")
    result = {
        "competitor_slug": slug,
        "base_url": base_url,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "pages": {},
        "overall_status": "success",
    }

    blocked_count = 0

    for page_type, paths in PAGE_SLUGS.items():
        page_data = None
        for path in paths:
            url = base_url + path
            print(f"    Fetching {url} ...", end=" ", flush=True)
            html, status = fetch_page(url)
            print(status)

            if status == "ok" and html:
                page_data = parse_page(html, url)
                page_data["fetch_status"] = "ok"
                break
            elif status == "blocked":
                blocked_count += 1

        if page_data is None:
            page_data = {
                "url": base_url + paths[0],
                "fetch_status": "blocked" if blocked_count else "not_found",
            }

        result["pages"][page_type] = page_data

    # Summarise overall status
    if blocked_count == len(PAGE_SLUGS):
        result["overall_status"] = "blocked"
    elif blocked_count > 0:
        result["overall_status"] = "partial"

    # Quick messaging summary from homepage
    hp = result["pages"].get("homepage", {})
    result["messaging_summary"] = {
        "primary_value_prop": (hp.get("h1") or [""])[0] or hp.get("hero_text", "")[:200],
        "key_ctas": hp.get("cta_buttons", []),
        "navigation": hp.get("nav_links", []),
    }

    return result


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Scrape a competitor website")
    parser.add_argument("--competitor", required=True, help="Competitor slug from competitors_approved.json")
    args = parser.parse_args()

    approved_path = TMP_PATH / "competitors_approved.json"
    if not approved_path.exists():
        print("[ERROR] No approved competitors found. Run: python tools/discover_competitors.py")
        sys.exit(1)

    approved = load_json(approved_path)
    target = next(
        (c for c in approved["competitors"] if c["slug"] == args.competitor),
        None,
    )
    if not target:
        slugs = [c["slug"] for c in approved["competitors"]]
        print(f"[ERROR] Competitor '{args.competitor}' not found. Available slugs: {slugs}")
        sys.exit(1)

    print(f"\n  Scraping: {target['name']} ({target['url']})\n")
    data = scrape_competitor(target["url"], target["slug"])
    data["competitor_name"] = target["name"]

    out_path = get_scraped_path(target["slug"]) / "website.json"
    save_json(out_path, data)

    status = data["overall_status"]
    icon = "[OK]" if status == "success" else "[PARTIAL]" if status == "partial" else "[BLOCKED]"
    print(f"\n  {icon} Saved to {out_path}  (status: {status})\n")


if __name__ == "__main__":
    main()
