"""
Discover competitors using Serper (Google Search) and get user approval.

Run: python tools/discover_competitors.py

Reads company_profile.json, runs 3 search queries, deduplicates results,
presents a numbered list for user selection, then saves the approved list
to .tmp/competitors_approved.json.
"""

import sys
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


def safe(text: str, max_len: int = 0) -> str:
    """Strip non-ASCII characters so Windows cp1252 terminal doesn't crash."""
    text = text.encode("ascii", errors="ignore").decode("ascii")
    if max_len and len(text) > max_len:
        text = text[:max_len]
    return text

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from tools.utils import (
    TMP_PATH,
    load_profile,
    save_json,
    web_search,
    slugify,
)


# --------------------------------------------------------------------------- #
# Competitor discovery
# --------------------------------------------------------------------------- #

def extract_domain(url: str) -> str:
    """Extract root domain from a URL (strips www.)."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        domain = re.sub(r"^www\.", "", domain).lower()
        return domain.split("/")[0]
    except Exception:
        return url.lower()


def extract_root_url(url: str) -> str:
    """Return scheme + domain only (no path)."""
    try:
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"
    except Exception:
        return url


_ARTICLE_WORDS = re.compile(
    r"^(\d+\s+)|(best|top|worst|alternatives?|vs\.?|compare|comparison|review|guide|list|how to)\b",
    re.IGNORECASE,
)

def _looks_like_article(title: str) -> bool:
    """Return True when a search result title is an article/list, not a company name."""
    return bool(_ARTICLE_WORDS.search(title))


def _domain_to_name(domain: str) -> str:
    """Turn 'monday.com' -> 'Monday.com', 'getorchestra.com' -> 'Orchestra'."""
    # Strip common TLDs/prefixes and capitalise
    base = domain.split(".")[0]
    base = re.sub(r"^(get|use|try|my|the|go)", "", base, flags=re.IGNORECASE)
    return base.capitalize() if base else domain


def discover_competitors(
    company_name: str,
    company_description: str,
    industry: str,
    company_url: str,
) -> list:
    """
    Runs 3 Serper queries and returns a deduplicated, ranked list of competitors.
    """
    year = datetime.now().year
    own_domain = extract_domain(company_url)

    queries = [
        f"{company_name} competitors alternatives",
        f"best {industry} software tools {year}",
        f"{company_description[:80]} top companies",
    ]

    # domain -> {name, url, snippet, sources, score}
    found: dict = {}

    for i, query in enumerate(queries, 1):
        print(f"  [{i}/3] Searching: \"{safe(query)}\"")
        try:
            results = web_search(query, num=10)
        except Exception as e:
            print(f"    [WARN] Query failed: {e}")
            continue

        organic = results.get("organic", [])
        for item in organic:
            link = item.get("link", "")
            title = item.get("title", "")
            snippet = item.get("snippet", "")

            domain = extract_domain(link)
            if not domain or domain == own_domain:
                continue
            # Skip review aggregators, news sites, and non-company pages
            skip_domains = {
                # Generic
                "google.com", "youtube.com", "facebook.com",
                "twitter.com", "x.com", "linkedin.com", "reddit.com",
                "wikipedia.org", "amazon.com", "apple.com", "microsoft.com",
                # Review/comparison sites
                "g2.com", "capterra.com", "getapp.com", "getapp.ca",
                "trustradius.com", "trustpilot.com", "glassdoor.com",
                "softwareworld.co", "serchen.com", "sourceforge.net",
                "alternativeto.net", "slashdot.org", "producthunt.com",
                "softwareadvice.com", "financesonline.com", "comparably.com",
                "peerspot.com", "gartner.com", "techvalidate.com",
                # News / tech media
                "forbes.com", "zdnet.com", "techradar.com", "pcmag.com",
                "cnet.com", "techrepublic.com", "inc.com", "entrepreneur.com",
                "businessnewsdaily.com", "theatlantic.com", "hbr.org",
                "thebalancesmb.com", "nytimes.com", "wsj.com", "bloomberg.com",
                "theverge.com", "wired.com", "fastcompany.com",
                # Job / general business
                "indeed.com", "glassdoor.com", "craft.co", "crunchbase.com",
                "owler.com", "zoominfo.com",
                # Dev / package index
                "github.com", "stackoverflow.com", "npmjs.com",
                "pypi.org", "lib.rs",
            }
            if domain in skip_domains:
                continue

            root_url = extract_root_url(link)
            # If the title looks like an article (starts with number, contains list words),
            # derive the company name from the domain instead.
            name_candidate = title.split(" - ")[0].split(" | ")[0].strip()
            if _looks_like_article(name_candidate):
                name_candidate = _domain_to_name(domain)

            if domain in found:
                found[domain]["score"] += 1
                found[domain]["sources"].append(i)
            else:
                found[domain] = {
                    "name": name_candidate,
                    "url": root_url,
                    "domain": domain,
                    "snippet": snippet[:200],
                    "sources": [i],
                    "score": 1,
                }

    # Sort by how many queries surfaced them (most relevant first)
    ranked = sorted(found.values(), key=lambda x: x["score"], reverse=True)
    return ranked


# --------------------------------------------------------------------------- #
# User approval
# --------------------------------------------------------------------------- #

def present_for_approval(competitors: list, company_name: str) -> list:
    """
    Prints numbered table, lets user select by number or 'all'.
    Also lets user manually add competitors not in the list.
    Returns the approved list.
    """
    if not competitors:
        print("\n  [!] No competitors found. Try updating your company description.")
        return []

    print(f"\n  Found {len(competitors)} potential competitors:\n")
    print(f"  {'#':<4} {'Name':<28} {'Domain':<28} {'Score':<6} Description")
    print(f"  {'-'*4} {'-'*28} {'-'*28} {'-'*6} {'-'*35}")

    for i, c in enumerate(competitors, 1):
        name = safe(c["name"], 27)
        domain = safe(c["domain"], 27)
        snippet = safe(c["snippet"], 35)
        print(f"  {i:<4} {name:<28} {domain:<28} {c['score']:<6} {snippet}")

    print()
    print("  Enter numbers to include (e.g. 1,3,5), 'all', or 'none':")
    while True:
        raw = input("  > ").strip().lower()
        if raw == "all":
            selected = list(competitors)
            break
        elif raw == "none":
            selected = []
            break
        else:
            try:
                indices = [int(x.strip()) - 1 for x in raw.split(",") if x.strip()]
                if all(0 <= i < len(competitors) for i in indices):
                    selected = [competitors[i] for i in indices]
                    break
                else:
                    print(f"  [!] Numbers must be between 1 and {len(competitors)}")
            except ValueError:
                print("  [!] Enter comma-separated numbers, 'all', or 'none'")

    # Manual additions
    print("\n  Add competitors manually? Format: Name | https://url.com")
    print("  (Press Enter to skip, or enter one per line. Empty line to finish.)")
    while True:
        raw = input("  > ").strip()
        if not raw:
            break
        if "|" in raw:
            parts = raw.split("|", 1)
            man_name = parts[0].strip()
            man_url = parts[1].strip()
            domain = extract_domain(man_url)
            selected.append({
                "name": man_name,
                "url": man_url,
                "domain": domain,
                "snippet": "Manually added",
                "sources": [],
                "score": 0,
                "manually_added": True,
            })
            print(f"    [OK] Added: {safe(man_name)} ({safe(domain)})")
        else:
            print("  [!] Use format: Name | https://url.com")

    return selected


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main():
    print("\n" + "=" * 55)
    print("  Competitor Discovery")
    print("=" * 55)

    profile = load_profile()
    company = profile["company"]

    print(f"\n  Company: {company['name']} ({company['industry']})")
    print(f"  Searching for competitors...\n")

    competitors = discover_competitors(
        company_name=company["name"],
        company_description=company["description"],
        industry=company["industry"],
        company_url=company["url"],
    )

    approved = present_for_approval(competitors, company["name"])

    if not approved:
        print("\n  No competitors selected. Exiting.")
        return

    # Build output with slugs
    approved_list = []
    for c in approved:
        approved_list.append({
            "name": c["name"],
            "url": c["url"],
            "domain": c["domain"],
            "slug": slugify(c["name"]),
            "snippet": c.get("snippet", ""),
            "manually_added": c.get("manually_added", False),
        })

    output = {
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "company_context": {
            "name": company["name"],
            "industry": company["industry"],
        },
        "competitors": approved_list,
    }

    out_path = TMP_PATH / "competitors_approved.json"
    save_json(out_path, output)

    print(f"\n  === Approved Competitors ({len(approved_list)}) ===")
    for c in approved_list:
        print(f"    - {safe(c['name'])} ({safe(c['domain'])})")
    print(f"\n  Saved to {out_path}")
    print(f"\n  Next step: run the research tools for each competitor.")
    print(f"  Or use the master workflow: workflows/generate_competitor_report.md\n")


if __name__ == "__main__":
    main()
