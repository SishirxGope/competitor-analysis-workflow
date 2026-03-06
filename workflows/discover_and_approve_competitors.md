# Workflow: Discover and Approve Competitors

## Objective
Use Google Search (via Serper) to automatically find competitors based on your company profile, present them for review, and save an approved list to drive the rest of the analysis.

## Prerequisites
- `company_profile.json` exists (run `setup_company_profile.md` first)
- `SERPER_API_KEY` is set in `.env`

## Serper usage note
The free tier provides **2,500 searches/month**. This workflow uses **3 searches per run**. Running it 20 times/month is well within the free tier.

## Steps

### 1. Run the discovery tool
```
python tools/discover_competitors.py
```

The tool runs 3 Google Search queries:
1. `"[company name] competitors alternatives"`
2. `"best [industry] software tools [year]"`
3. `"[description keywords] top companies"`

Results are deduplicated, ranked by how many queries surfaced them, and displayed as a numbered table.

### 2. Review and approve
You'll see a table like:
```
  #   Name                 Domain                Score  Description
  1   Competitor A         competitora.com        3      Leading platform for...
  2   Competitor B         competitorb.com        2      Project management...
  ...
```

Enter the numbers you want to include (e.g. `1,2,4,6`), or `all`, or `none`.

After that you can manually add competitors not in the list using the format:
```
Name | https://url.com
```

### 3. Confirm saved list
The approved list is saved to `.tmp/competitors_approved.json`. You can re-run this step at any time to update the list.

## Edge cases
- **Own company appears**: The tool strips your own domain from results automatically.
- **Irrelevant results**: Manually remove them by not selecting their number. You can always add relevant ones manually.
- **No results returned**: Check your `SERPER_API_KEY` is correct and has remaining quota. Also try broadening your company description.
- **Results look wrong**: Your company description in `company_profile.json` drives query quality. Update it via `setup_profile.py` if needed.

## Output
- `.tmp/competitors_approved.json` — list of approved competitors with name, URL, domain, slug

## Next step
`workflows/research_competitor.md` — run research for each approved competitor.
