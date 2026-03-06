# Competitor Analysis Workflow

Automatically researches your competitors and produces a **branded PDF report** — using free APIs.

---

## What It Does

Give it your company info once. From then on, run it on demand to:

1. **Discover competitors** — searches Google to find who you're competing against
2. **Scrape their websites** — grabs homepage, pricing, and about pages
3. **Research reviews** — pulls ratings and themes from G2, Trustpilot, and Capterra
4. **Map their SEO** — finds their blog presence, content strategy, and keyword targeting
5. **AI analysis** — sends everything to Gemini and gets back structured intelligence
6. **Generate a PDF** — branded with your logo, colors, and fonts

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Add your API keys to `.env`

```
GEMINI_API_KEY=...       # FREE — no credit card: https://ai.google.dev
SERPER_API_KEY=...       # FREE tier (2,500 searches/month): https://serper.dev
```

### 3. Set up your company profile

```bash
python tools/setup_profile.py
```

This saves your company info and branding (logo path, hex colors, font names) to `company_profile.json`.

### 4. Run the full workflow

```bash
# Step 1 — Find and approve competitors
python tools/discover_competitors.py

# Step 2 — Research each approved competitor (run for each slug)
python tools/scrape_website.py --competitor {slug}
python tools/research_reviews.py --competitor {slug}
python tools/research_seo.py --competitor {slug}

# Step 3 — AI analysis
python tools/analyze_competitor.py --competitor {slug}

# Step 4 — Generate PDF
python tools/generate_report.py
```

The PDF is saved to `.tmp/report/competitor_analysis_{date}.pdf`.

### Try it without any API keys (demo mode)

```bash
python tools/seed_demo_data.py
```

Generates a full PDF with realistic fake data (TaskFlow vs Monday.com, Asana, ClickUp). No keys needed — good for showing clients.

---

## File Structure

```
tools/
  setup_profile.py          # One-time company + branding setup
  discover_competitors.py   # Google search → approve list
  scrape_website.py         # Fetch competitor websites
  research_reviews.py       # Pull review data from G2/Trustpilot/Capterra
  research_seo.py           # Map SEO and content strategy
  analyze_competitor.py     # Gemini AI analysis → structured JSON
  generate_report.py        # JSON → branded PDF
  seed_demo_data.py         # Generate demo PDF with no API keys
  utils.py                  # Shared helpers

workflows/                  # Step-by-step SOPs for running each phase
.tmp/                       # Intermediate data (regenerated each run)
  scraped/{slug}/           # Raw scraped data per competitor
  analysis/{slug}_analysis.json
  report/                   # Final PDF output
company_profile.json        # Your company info + branding (persistent)
.env                        # API keys (never commit this)
```

---

## PDF Report Contents

1. **Cover page** — your logo, report title, date
2. **Executive summary** — top threats and opportunities across all competitors
3. **Per-competitor sections** — positioning, pricing, customer sentiment, SEO presence, strengths, weaknesses, and what it means for you
4. **Opportunities** — synthesised recommendations based on competitor gaps

---

## API Keys

| Key | Cost | Where to get it |
|---|---|---|
| `GEMINI_API_KEY` | Free (no CC) | [ai.google.dev](https://ai.google.dev) |
| `SERPER_API_KEY` | Free (2,500/month) | [serper.dev](https://serper.dev) |
| `ANTHROPIC_API_KEY` | Paid (optional) | [console.anthropic.com](https://console.anthropic.com) |

The workflow auto-selects whichever LLM key is available (Anthropic first, Gemini fallback). Same for search (Serper first, Brave fallback).

---

## Requirements

- Python 3.7+
- Windows, macOS, or Linux
- No system libraries required (PDF generation is pure Python via ReportLab)
