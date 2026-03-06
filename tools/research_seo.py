"""
Research competitor SEO and content strategy using Serper (Google Search).

Run: python tools/research_seo.py --competitor <slug>

Searches for the competitor's blog/content presence, keyword themes,
and organic visibility signals. Saves to .tmp/scraped/{slug}/seo.json
"""

import argparse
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
# SEO research
# --------------------------------------------------------------------------- #

def research_seo(competitor_name: str, competitor_domain: str) -> dict:
    """
    Runs targeted Serper queries to map the competitor's content and SEO presence.
    """
    results_data = {}

    queries = {
        "blog_content": f"site:{competitor_domain} blog OR guide OR tips OR how-to",
        "keyword_themes": f"{competitor_name} software features benefits",
        "comparison_pages": f"{competitor_name} vs OR alternative OR compared",
        "case_studies": f"site:{competitor_domain} case study OR customer story OR success story",
        "industry_rankings": f"best {competitor_name} alternatives ranking",
    }

    for key, query in queries.items():
        print(f"    Searching: {query}")
        try:
            raw = web_search(query, num=8)
            organic = raw.get("organic", [])
            results_data[key] = {
                "query": query,
                "result_count": len(organic),
                "results": [
                    {
                        "title": item.get("title", "")[:120],
                        "link": item.get("link", ""),
                        "snippet": item.get("snippet", "")[:250],
                    }
                    for item in organic
                ],
            }
        except Exception as e:
            print(f"    [WARN] Query '{key}' failed: {e}")
            results_data[key] = {"query": query, "error": str(e)}

    # Extract keyword themes from the comparison query results
    keyword_hints = []
    comp_results = results_data.get("keyword_themes", {}).get("results", [])
    for item in comp_results:
        snippet = item.get("snippet", "")
        # Pull capitalised phrases / product terms
        words = [w.strip(",.") for w in snippet.split() if len(w) > 4]
        keyword_hints.extend(words[:5])
    keyword_hints = list(dict.fromkeys(keyword_hints))[:20]  # deduplicate, keep order

    # Estimate content volume
    blog_count = results_data.get("blog_content", {}).get("result_count", 0)
    case_study_count = results_data.get("case_studies", {}).get("result_count", 0)
    comparison_count = results_data.get("comparison_pages", {}).get("result_count", 0)

    content_level = "low"
    if blog_count >= 6:
        content_level = "high"
    elif blog_count >= 3:
        content_level = "medium"

    # Collect comparison mentions (competitors of competitors = adjacent players)
    comparison_snippets = [
        r["snippet"] for r in results_data.get("comparison_pages", {}).get("results", [])
    ][:6]

    return {
        "competitor_name": competitor_name,
        "competitor_domain": competitor_domain,
        "researched_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "content_level": content_level,
            "blog_articles_found": blog_count,
            "case_studies_found": case_study_count,
            "comparison_pages_found": comparison_count,
            "keyword_themes": keyword_hints,
        },
        "comparison_snippets": comparison_snippets,
        "raw_results": results_data,
    }


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Research competitor SEO")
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
        print(f"[ERROR] Slug '{args.competitor}' not found.")
        sys.exit(1)

    print(f"\n  Researching SEO: {target['name']} ({target['domain']})\n")
    data = research_seo(target["name"], target["domain"])

    out_path = get_scraped_path(target["slug"]) / "seo.json"
    save_json(out_path, data)

    s = data["summary"]
    print(f"\n  [OK] Saved to {out_path}")
    print(f"       Content level: {s['content_level']} | Blog: {s['blog_articles_found']} | Case studies: {s['case_studies_found']}\n")


if __name__ == "__main__":
    main()
