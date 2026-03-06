"""
Shared utility functions used across all tools.
No API calls are made here — pure helpers only.
"""

import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
PROFILE_PATH = ROOT / "company_profile.json"
TMP_PATH = ROOT / ".tmp"


def load_profile() -> dict:
    """Load company_profile.json. Raises FileNotFoundError if not set up yet."""
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(
            "No company profile found. Run: python tools/setup_profile.py"
        )
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_profile(profile: dict) -> None:
    """Write company_profile.json."""
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)


def slugify(name: str) -> str:
    """Convert 'Acme Corp' -> 'acme-corp' for use in file paths."""
    name = name.lower().strip()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[\s_]+", "-", name)
    name = re.sub(r"-+", "-", name)
    return name.strip("-")


def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_env(key: str) -> str:
    """
    Load from environment or .env file.
    Raises EnvironmentError if key is missing or empty.
    """
    val = os.environ.get(key, "").strip()
    if not val:
        env_path = ROOT / ".env"
        if env_path.exists():
            with open(env_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, _, v = line.partition("=")
                        v = v.split("#")[0].strip()  # strip inline comments
                        if k.strip() == key and v:
                            return v
        raise EnvironmentError(
            f"Missing required env var: {key}\n"
            f"Add it to your .env file: {env_path}"
        )
    return val


def serper_search(query: str, api_key: str, num: int = 10) -> dict:
    """
    Execute a single Serper Google Search query.
    Returns a normalised dict with an 'organic' key containing a list of
    {title, link, snippet} dicts — same shape as brave_search output.
    """
    import requests

    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json",
    }
    payload = {"q": query, "num": num}

    resp = requests.post(url, json=payload, headers=headers, timeout=15)

    if resp.status_code == 429:
        raise RuntimeError(
            "Serper rate limit hit. Wait a moment or check your plan at serper.dev"
        )
    resp.raise_for_status()
    return resp.json()


def brave_search(query: str, api_key: str, num: int = 10) -> dict:
    """
    Execute a Brave Search API query (free tier: 2,000 queries/month, no CC).
    Sign up at: https://api.search.brave.com/app/dashboard

    Returns a normalised dict with an 'organic' key so it is a drop-in
    replacement for serper_search() output.
    """
    import requests

    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key,
    }
    params = {"q": query, "count": min(num, 20)}

    resp = requests.get(url, headers=headers, params=params, timeout=15)

    if resp.status_code == 429:
        raise RuntimeError(
            "Brave Search rate limit hit. Free tier allows 2,000 queries/month."
        )
    resp.raise_for_status()
    raw = resp.json()

    # Normalise to the same 'organic' structure used by the rest of the tools
    results = []
    for item in raw.get("web", {}).get("results", []):
        results.append({
            "title": item.get("title", ""),
            "link": item.get("url", ""),
            "snippet": item.get("description", ""),
        })

    return {"organic": results}


def web_search(query: str, num: int = 10) -> dict:
    """
    Auto-select search provider based on available API keys in .env.
    Tries SERPER_API_KEY first, then BRAVE_API_KEY.
    Raises EnvironmentError if neither is configured.
    """
    try:
        key = get_env("SERPER_API_KEY")
        return serper_search(query, key, num)
    except EnvironmentError:
        pass

    try:
        key = get_env("BRAVE_API_KEY")
        return brave_search(query, key, num)
    except EnvironmentError:
        pass

    raise EnvironmentError(
        "No search API key found. Add one of these to your .env file:\n"
        "  SERPER_API_KEY  - free signup (no CC): https://serper.dev\n"
        "  BRAVE_API_KEY   - free signup (no CC): https://api.search.brave.com/app/dashboard"
    )


def get_scraped_path(slug: str) -> Path:
    return TMP_PATH / "scraped" / slug


def get_analysis_path(slug: str) -> Path:
    return TMP_PATH / "analysis" / f"{slug}_analysis.json"


BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/121.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


def fetch_page(url: str, retries: int = 2, delay: float = 1.5):
    """
    GET a URL with browser headers. Returns (html_content, status).
    status is one of: "ok", "blocked", "timeout", "error"
    Never raises — always returns a tuple.
    """
    import requests

    for attempt in range(retries + 1):
        try:
            resp = requests.get(url, headers=BROWSER_HEADERS, timeout=15)
            if resp.status_code in (403, 401):
                return "", "blocked"
            if resp.status_code == 429:
                if attempt < retries:
                    time.sleep(delay * (attempt + 1))
                    continue
                return "", "blocked"
            resp.raise_for_status()
            html = resp.text

            # Detect Cloudflare / CAPTCHA blocks
            lower = html.lower()
            if any(
                marker in lower
                for marker in [
                    "cf-browser-verification",
                    "just a moment",
                    "checking your browser",
                    "enable javascript and cookies",
                ]
            ):
                return html, "blocked"
            if "captcha" in lower and len(html) < 10000:
                return html, "blocked"

            return html, "ok"

        except requests.Timeout:
            return "", "timeout"
        except Exception:
            if attempt < retries:
                time.sleep(delay)
            else:
                return "", "error"

    return "", "error"
