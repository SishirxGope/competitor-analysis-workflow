# Workflow: Generate Competitor Analysis Report

**This is the master workflow. Follow it end-to-end each time you want a fresh report.**

## Objective
Produce a branded, print-ready PDF competitor analysis covering messaging, pricing, reviews, and SEO for each approved competitor, with actionable insights for your business.

## Prerequisites
- Python installed with all dependencies: `pip install -r requirements.txt`
- `.env` file has both keys filled in:
  - `ANTHROPIC_API_KEY` — get from [console.anthropic.com](https://console.anthropic.com)
  - `SERPER_API_KEY` — get from [serper.dev](https://serper.dev) (free tier available)
- Company profile set up: `company_profile.json` exists (run `setup_company_profile.md` once)
- WeasyPrint working: test with `python -c "from weasyprint import HTML; print('OK')"` — if this fails, see WeasyPrint install note below

---

## Step 1 — (First time only) Set up your company profile
```
python tools/setup_profile.py
```
Skip if `company_profile.json` already exists and is up to date.

---

## Step 2 — Discover and approve competitors
```
python tools/discover_competitors.py
```
Review the numbered list, select which competitors to include, optionally add manual ones.
Repeat this step whenever you want to update your competitor list.

---

## Step 3 — Research each competitor

For each competitor in your approved list, run all three research tools.
Replace `<slug>` with the competitor slug shown in `.tmp/competitors_approved.json`.

```
python tools/scrape_website.py --competitor <slug>
python tools/research_reviews.py --competitor <slug>
python tools/research_seo.py --competitor <slug>
```

Repeat for every competitor. All data saves automatically to `.tmp/scraped/<slug>/`.

---

## Step 4 — AI analysis (Claude)

Analyze all approved competitors in one command:
```
python tools/analyze_competitor.py --all
```

Or analyze a single competitor:
```
python tools/analyze_competitor.py --competitor <slug>
```

This calls the Claude API and produces structured JSON analysis for each competitor.
Output: `.tmp/analysis/<slug>_analysis.json`

**Cost note**: Each competitor uses ~1,000–1,500 input tokens + ~500 output tokens ≈ ~$0.01–0.02 per competitor on claude-sonnet-4-6 pricing. Analyzing 10 competitors costs roughly $0.10–0.20 total.

---

## Step 5 — Generate the branded PDF
```
python tools/generate_report.py
```

This reads your company profile (logo, colors, fonts), loads all analysis files, renders a branded HTML report, and converts it to PDF using WeasyPrint.

Output: `.tmp/report/competitor_analysis_YYYY-MM-DD.pdf`

To specify a custom output path:
```
python tools/generate_report.py --output /path/to/my_report.pdf
```

---

## Full run (copy-paste reference)

```bash
# One-time setup (skip after first run)
python tools/setup_profile.py

# Each report run:
python tools/discover_competitors.py

# Repeat for each approved slug:
python tools/scrape_website.py --competitor <slug>
python tools/research_reviews.py --competitor <slug>
python tools/research_seo.py --competitor <slug>

# AI analysis + PDF:
python tools/analyze_competitor.py --all
python tools/generate_report.py
```

---

## Troubleshooting

**WeasyPrint installation issues (Windows)**
WeasyPrint requires GTK/Cairo system libraries on Windows. Recommended install:
1. Install [MSYS2](https://www.msys2.org/)
2. In MSYS2 shell: `pacman -S mingw-w64-x86_64-python-weasyprint`
3. Or use the Windows installer from the WeasyPrint docs: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html

**PDF opens but branding looks wrong**
- Check `company_profile.json` has correct hex colors (must start with `#`)
- Check the logo file still exists at the path in `company_profile.json`
- Run `python tools/setup_profile.py` to update the profile

**Competitor data is outdated**
Delete the relevant `.tmp/scraped/<slug>/` folder and re-run the three research tools.
The `.tmp/` directory is fully disposable.

**Claude API errors**
- Check `ANTHROPIC_API_KEY` is set correctly in `.env`
- Check you have API credits at console.anthropic.com
- If a specific competitor fails, re-run: `python tools/analyze_competitor.py --competitor <slug>`

**Missing analysis files**
If `generate_report.py` reports missing analyses, run:
```
python tools/analyze_competitor.py --all
```
Then re-run `generate_report.py`.

---

## Output
- **PDF**: `.tmp/report/competitor_analysis_YYYY-MM-DD.pdf` — share this directly or upload to Google Drive
- **Intermediate HTML**: `.tmp/report/report.html` — useful for debugging layout issues
- **All raw data**: `.tmp/scraped/` and `.tmp/analysis/` — retain for reference or re-analysis

## Refresh cadence suggestion
- **Monthly**: Full run (re-discover competitors + fresh research + new PDF)
- **Ad hoc**: Re-run from Step 4 if you just want a refreshed analysis without re-scraping
