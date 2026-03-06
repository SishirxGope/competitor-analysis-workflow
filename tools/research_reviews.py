"""
Research competitor reviews using Serper (Google Search).

Run: python tools/research_reviews.py --competitor <slug>

Searches G2, Trustpilot, Capterra, and Google reviews for the competitor,
extracts rating/sentiment signals, and saves to .tmp/scraped/{slug}/reviews.json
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
    get_scraped_path,
    load_json,
    save_json,
    web_search,
)


# --------------------------------------------------------------------------- #
# Rating extraction
# --------------------------------------------------------------------------- #

def extract_rating(text: str):
    """Extract a numeric rating (e.g. 4.5, 4/5) from text."""
    patterns = [
        r"(\d+\.?\d*)\s*/\s*5",
        r"rated?\s+(\d+\.?\d*)\s+out\s+of\s+5",
        r"(\d+\.?\d*)\s+stars?",
        r"(\d+\.?\d*)/5",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            val = float(match.group(1))
            if 0 <= val <= 5:
                return round(val, 1)
    return None


def extract_review_count(text: str):
    """Extract review count from snippets like '1,234 reviews'."""
    match = re.search(r"([\d,]+)\s+reviews?", text, re.IGNORECASE)
    if match:
        try:
            return int(match.group(1).replace(",", ""))
        except ValueError:
            pass
    return None


# --------------------------------------------------------------------------- #
# Review research
# --------------------------------------------------------------------------- #

REVIEW_SITES = [
    ("g2", "site:g2.com"),
    ("trustpilot", "site:trustpilot.com"),
    ("capterra", "site:capterra.com"),
    ("getapp", "site:getapp.com"),
]


def research_reviews(competitor_name: str) -> dict:
    """
    Runs targeted Serper queries for reviews of the competitor.
    Returns structured review data.
    """
    reviews_by_site = {}
    all_snippets = []

    # Per-platform searches
    for site_key, site_filter in REVIEW_SITES:
        query = f"{competitor_name} reviews {site_filter}"
        print(f"    Searching: {query}")
        try:
            results = web_search(query, num=5)
            organic = results.get("organic", [])
            site_data = {
                "platform": site_key,
                "results": [],
                "rating": None,
                "review_count": None,
            }
            for item in organic:
                snippet = item.get("snippet", "")
                title = item.get("title", "")
                combined = f"{title} {snippet}"
                all_snippets.append(snippet)

                rating = extract_rating(combined)
                count = extract_review_count(combined)

                if rating and not site_data["rating"]:
                    site_data["rating"] = rating
                if count and not site_data["review_count"]:
                    site_data["review_count"] = count

                site_data["results"].append({
                    "title": title[:120],
                    "snippet": snippet[:300],
                    "link": item.get("link", ""),
                })
            reviews_by_site[site_key] = site_data
        except Exception as e:
            print(f"    [WARN] {site_key} search failed: {e}")
            reviews_by_site[site_key] = {"platform": site_key, "error": str(e)}

    # General sentiment search
    query = f'"{competitor_name}" pros cons users say'
    print(f"    Searching: {query}")
    general_snippets = []
    try:
        results = web_search(query, num=8)
        for item in results.get("organic", []):
            snippet = item.get("snippet", "")
            if snippet:
                general_snippets.append(snippet[:300])
                all_snippets.append(snippet)
    except Exception as e:
        print(f"    [WARN] General sentiment search failed: {e}")

    # Aggregate best available rating
    ratings = [
        v["rating"] for v in reviews_by_site.values()
        if isinstance(v, dict) and v.get("rating")
    ]
    counts = [
        v["review_count"] for v in reviews_by_site.values()
        if isinstance(v, dict) and v.get("review_count")
    ]

    return {
        "competitor_name": competitor_name,
        "researched_at": datetime.now(timezone.utc).isoformat(),
        "aggregate": {
            "best_rating": max(ratings) if ratings else None,
            "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
            "total_reviews_found": sum(counts) if counts else None,
        },
        "by_platform": reviews_by_site,
        "general_sentiment_snippets": general_snippets[:6],
        "all_snippets": all_snippets[:20],
    }


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Research competitor reviews")
    parser.add_argument("--competitor", required=True, help="Competitor slug")
    args = parser.parse_args()

    approved_path = TMP_PATH / "competitors_approved.json"
    if not approved_path.exists():
        print("[ERROR] Run discover_competitors.py first.")
        sys.exit(1)

    approved = load_json(approved_path)
    target = next(
        (c for c in approved["competitors"] if c["slug"] == args.competitor),
        None,
    )
    if not target:
        print(f"[ERROR] Slug '{args.competitor}' not found in approved list.")
        sys.exit(1)

    print(f"\n  Researching reviews: {target['name']}\n")
    data = research_reviews(target["name"])

    out_path = get_scraped_path(target["slug"]) / "reviews.json"
    save_json(out_path, data)

    agg = data["aggregate"]
    print(f"\n  [OK] Saved to {out_path}")
    print(f"       Rating: {agg['avg_rating']} avg | Reviews found: {agg['total_reviews_found']}\n")


if __name__ == "__main__":
    main()
