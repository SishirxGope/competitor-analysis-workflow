"""
Use Claude to synthesize all scraped research into a structured competitor analysis.

Run: python tools/analyze_competitor.py --competitor <slug>
     python tools/analyze_competitor.py --all   (analyze all approved competitors)

Reads website.json, reviews.json, seo.json from .tmp/scraped/{slug}/
and writes a structured analysis to .tmp/analysis/{slug}_analysis.json
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from tools.utils import (
    TMP_PATH,
    get_analysis_path,
    get_env,
    get_scraped_path,
    load_json,
    load_profile,
    save_json,
)


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #

def load_competitor_data(slug: str) -> dict:
    """Load all scraped data files for a competitor. Missing files return {}."""
    base = get_scraped_path(slug)
    data = {}

    for key, filename in [("website", "website.json"), ("reviews", "reviews.json"), ("seo", "seo.json")]:
        path = base / filename
        if path.exists():
            data[key] = load_json(path)
        else:
            data[key] = {}

    return data


def build_prompt(competitor_name: str, competitor_url: str, company: dict, raw: dict) -> str:
    """Build the analysis prompt for Claude."""

    website_data = raw.get("website", {})
    reviews_data = raw.get("reviews", {})
    seo_data = raw.get("seo", {})

    # Condense website info
    pages = website_data.get("pages", {})
    homepage = pages.get("homepage", {})
    pricing_page = pages.get("pricing", {})

    website_summary = {
        "overall_status": website_data.get("overall_status", "unknown"),
        "value_prop": website_data.get("messaging_summary", {}).get("primary_value_prop", ""),
        "key_ctas": website_data.get("messaging_summary", {}).get("key_ctas", []),
        "homepage_h1": homepage.get("h1", []),
        "homepage_h2": homepage.get("h2", [])[:6],
        "meta_description": homepage.get("meta_description", ""),
        "pricing_signals": (pricing_page.get("pricing_signals") or homepage.get("pricing_signals", []))[:10],
        "nav_links": homepage.get("nav_links", []),
    }

    # Condense reviews
    agg = reviews_data.get("aggregate", {})
    reviews_summary = {
        "avg_rating": agg.get("avg_rating"),
        "total_reviews": agg.get("total_reviews_found"),
        "general_snippets": reviews_data.get("general_sentiment_snippets", [])[:4],
        "platform_ratings": {
            k: {"rating": v.get("rating"), "review_count": v.get("review_count")}
            for k, v in reviews_data.get("by_platform", {}).items()
            if isinstance(v, dict) and (v.get("rating") or v.get("review_count"))
        },
    }

    # Condense SEO
    seo_summary = seo_data.get("summary", {})
    comp_snippets = seo_data.get("comparison_snippets", [])[:3]

    prompt = f"""You are a senior competitive intelligence analyst. Analyze this competitor and produce a structured JSON report.

## Our Company
- Name: {company['name']}
- Description: {company['description']}
- Industry: {company['industry']}
- URL: {company['url']}

## Competitor Being Analyzed
- Name: {competitor_name}
- URL: {competitor_url}

## Raw Research Data

### Website & Messaging
```json
{json.dumps(website_summary, indent=2)}
```

### Reviews & Customer Sentiment
```json
{json.dumps(reviews_summary, indent=2)}
```

### SEO & Content
```json
{json.dumps(seo_summary, indent=2)}
```

### Comparison Context
{chr(10).join(f'- {s}' for s in comp_snippets) if comp_snippets else '(no comparison data)'}

---

Produce a JSON object with EXACTLY this structure (no markdown, just JSON):

{{
  "competitor_name": "{competitor_name}",
  "competitor_url": "{competitor_url}",
  "analyzed_at": "{datetime.now(timezone.utc).isoformat()}",
  "positioning": {{
    "primary_value_prop": "their main headline/promise in 1-2 sentences",
    "target_audience": "who they sell to",
    "key_differentiators": ["up to 4 things they emphasize as unique"],
    "tone": "professional / casual / technical / etc",
    "pricing_model": "freemium / subscription / per-user / enterprise / unknown"
  }},
  "pricing": {{
    "summary": "1-2 sentence summary of their pricing approach",
    "free_tier": true | false | null,
    "price_signals": ["any specific prices or plan names found"],
    "pricing_transparency": "transparent / opaque / partial"
  }},
  "customer_sentiment": {{
    "overall_rating": null or number out of 5,
    "sentiment": "positive / mixed / negative / unknown",
    "top_praise": ["up to 3 things customers love"],
    "top_complaints": ["up to 3 recurring complaints"],
    "review_volume": "high (>500) / medium (50-500) / low (<50) / unknown"
  }},
  "seo_and_content": {{
    "content_investment": "high / medium / low",
    "blog_presence": true | false,
    "content_themes": ["up to 4 topic areas they publish about"],
    "comparison_targeting": true | false
  }},
  "strengths": ["up to 4 clear competitive strengths"],
  "weaknesses": ["up to 4 potential weaknesses or gaps"],
  "opportunities_for_us": [
    "up to 4 specific, actionable opportunities our company ({company['name']}) could exploit based on this competitor's gaps"
  ],
  "threat_level": "high / medium / low",
  "threat_reasoning": "1-2 sentences explaining the threat level rating",
  "data_quality": "good / partial / limited"
}}

Base your analysis strictly on the data provided. Where data is missing, use null or note uncertainty rather than guessing. Be direct and specific — avoid generic filler.
"""
    return prompt


# --------------------------------------------------------------------------- #
# LLM API calls — Claude and Gemini (free)
# --------------------------------------------------------------------------- #

def _strip_code_fences(text: str) -> str:
    """Remove ```json ... ``` wrappers that LLMs sometimes add."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
        if text.endswith("```"):
            text = text[:-3].strip()
    return text


def analyze_with_claude(prompt: str, api_key: str) -> dict:
    """
    Send prompt to Claude via Anthropic REST API (no Python SDK needed, Python 3.7 compatible).
    """
    import requests

    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": "claude-sonnet-4-6",
            "max_tokens": 2000,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=60,
    )
    resp.raise_for_status()
    return json.loads(_strip_code_fences(resp.json()["content"][0]["text"]))


def analyze_with_gemini(prompt: str, api_key: str) -> dict:
    """
    Send prompt to Google Gemini 1.5 Flash via REST (no Python SDK, Python 3.7 compatible).
    Free tier: 15 RPM, 1,500 requests/day — no credit card required.
    Sign up at: https://ai.google.dev
    """
    import requests

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash-lite:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 2000, "temperature": 0.2},
    }
    for attempt in range(4):
        resp = requests.post(url, json=payload, timeout=60)
        if resp.status_code == 429:
            wait = 15 * (attempt + 1)
            print(f"    Rate limited. Waiting {wait}s before retry...")
            import time; time.sleep(wait)
            continue
        resp.raise_for_status()
        data = resp.json()
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(_strip_code_fences(raw_text))
    resp.raise_for_status()  # re-raise if all retries exhausted


def analyze_with_llm(prompt: str) -> dict:
    """
    Auto-select LLM provider based on available API keys in .env.
    Priority: ANTHROPIC_API_KEY then GEMINI_API_KEY.
    Key lookup uses EnvironmentError; API call errors propagate directly.
    """
    from tools.utils import get_env

    # Try Anthropic first
    try:
        key = get_env("ANTHROPIC_API_KEY")
    except EnvironmentError:
        key = None
    if key:
        print("    Using Claude (Anthropic)...")
        return analyze_with_claude(prompt, key)

    # Try Gemini
    try:
        key = get_env("GEMINI_API_KEY")
    except EnvironmentError:
        key = None
    if key:
        print("    Using Gemini 1.5 Flash (Google - free tier)...")
        return analyze_with_gemini(prompt, key)

    raise EnvironmentError(
        "No LLM API key found. Add one of these to your .env file:\n"
        "  ANTHROPIC_API_KEY  - paid, at console.anthropic.com\n"
        "  GEMINI_API_KEY     - FREE, no CC needed: https://ai.google.dev"
    )


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def analyze_competitor(slug: str, competitor_name: str, competitor_url: str, company: dict) -> dict:
    print(f"    Loading research data for '{slug}'...")
    raw = load_competitor_data(slug)

    has_data = any(raw[k] for k in ["website", "reviews", "seo"])
    if not has_data:
        print(f"    [WARN] No scraped data found for '{slug}'. Run research tools first.")
        return {}

    prompt = build_prompt(competitor_name, competitor_url, company, raw)
    analysis = analyze_with_llm(prompt)

    out_path = get_analysis_path(slug)
    save_json(out_path, analysis)
    print(f"    [OK] Analysis saved to {out_path}")
    return analysis


def main():
    parser = argparse.ArgumentParser(description="Analyze a competitor with an LLM")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--competitor", help="Single competitor slug")
    group.add_argument("--all", action="store_true", help="Analyze all approved competitors")
    args = parser.parse_args()

    approved_path = TMP_PATH / "competitors_approved.json"
    if not approved_path.exists():
        print("[ERROR] Run discover_competitors.py first.")
        sys.exit(1)

    approved = load_json(approved_path)
    profile = load_profile()
    company = profile["company"]

    if args.all:
        targets = approved["competitors"]
    else:
        target = next(
            (c for c in approved["competitors"] if c["slug"] == args.competitor),
            None,
        )
        if not target:
            print(f"[ERROR] Slug '{args.competitor}' not found.")
            sys.exit(1)
        targets = [target]

    print(f"\n  Analyzing {len(targets)} competitor(s)...\n")
    for t in targets:
        print(f"  -> {t['name']}")
        analyze_competitor(t["slug"], t["name"], t["url"], company)

    print(f"\n  Done. Analysis files in {TMP_PATH / 'analysis'}/\n")


if __name__ == "__main__":
    main()
