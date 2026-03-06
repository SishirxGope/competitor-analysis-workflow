# Workflow: Research a Competitor

## Objective
Gather raw data on a single competitor across three dimensions: website/messaging, customer reviews, and SEO/content strategy. This feeds into the AI analysis step.

## Prerequisites
- `.tmp/competitors_approved.json` exists (run `discover_and_approve_competitors.md` first)
- `SERPER_API_KEY` is set in `.env` (for reviews and SEO research)
- `requests` and `beautifulsoup4` are installed (for website scraping — no API key needed)

## Steps

Run all three tools for each competitor. Replace `<slug>` with the competitor's slug (e.g. `procore`, `buildertrend`). Slugs are listed in `.tmp/competitors_approved.json`.

### Step 1: Scrape their website
```
python tools/scrape_website.py --competitor <slug>
```
Fetches: homepage, pricing page, about page, features page.
Extracts: value prop, H1/H2 headings, CTA buttons, nav links, pricing signals.
Output: `.tmp/scraped/<slug>/website.json`

### Step 2: Research reviews
```
python tools/research_reviews.py --competitor <slug>
```
Searches: G2, Trustpilot, Capterra, GetApp for ratings and review snippets.
Extracts: star ratings, review counts, praise/complaint themes.
Output: `.tmp/scraped/<slug>/reviews.json`

### Step 3: Research SEO & content
```
python tools/research_seo.py --competitor <slug>
```
Searches: their blog/content volume, keyword themes, comparison pages.
Output: `.tmp/scraped/<slug>/seo.json`

## To run for ALL competitors at once
Use a shell loop or run commands sequentially:
```bash
# Example for multiple competitors
for slug in procore buildertrend fieldwire; do
  python tools/scrape_website.py --competitor $slug
  python tools/research_reviews.py --competitor $slug
  python tools/research_seo.py --competitor $slug
done
```

## Edge cases

**Website blocked (Cloudflare / 403)**
- Tool marks the website status as `"blocked"` and continues
- Review and SEO data may still be gathered even if scraping fails
- The analysis step handles missing data gracefully with `null` values
- If a competitor is critical, try visiting their site manually and noting key info to provide context

**No reviews found**
- Some newer or niche competitors have few reviews — this is valid data (low review volume = weak social proof, which is itself an insight)
- The Serper query still looks for general sentiment signals even without formal reviews

**Serper quota running low**
- Each competitor uses ~6 Serper searches (2 for reviews × 4 platforms reduced to 1 + 5 for SEO)
- Free tier: 2,500/month — sufficient for 10+ competitors per week
- If quota is tight, run only the scraping step (free, no API) and skip reviews/SEO; the analysis will note missing data

## Output
For each competitor slug:
- `.tmp/scraped/<slug>/website.json`
- `.tmp/scraped/<slug>/reviews.json`
- `.tmp/scraped/<slug>/seo.json`

## Next step
`tools/analyze_competitor.py` — send collected data to Claude for structured analysis.
Or proceed directly to `workflows/generate_competitor_report.md` which runs everything end-to-end.
