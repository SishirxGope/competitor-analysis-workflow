# Workflow: Setup Company Profile

**Run this once before using any other workflows.**

## Objective
Capture the company's identity and branding into `company_profile.json` so it can be used by all other tools automatically.

## When to run
- First time setup
- When your branding changes (logo, colors, fonts)
- When your company description or focus changes significantly (affects competitor discovery)

## Required inputs
Have the following ready before starting:
- Your company name, a 1–2 sentence description of what you do, your industry/niche, and your website URL
- Your logo file (PNG, JPG, or SVG) — the full file path on this machine
- Your brand hex colors: primary, secondary, accent, background, text (dark), text (light)
- Your font names — must be available on [Google Fonts](https://fonts.google.com)

## Steps

### 1. Run the setup wizard
```
python tools/setup_profile.py
```

The wizard will prompt you for all required info. If a profile already exists, current values are shown as defaults — press Enter to keep them.

### 2. Verify the output
After completion, check that `company_profile.json` exists in the project root and contains correct values. You can open it in any text editor.

### 3. Test your logo path
Make sure the logo file path you provided is accessible. The PDF generator embeds the logo directly, so the file must exist at that path every time you run a report.

## Edge cases
- **SVG logos**: Supported, but require `cairo` and `librsvg` system libraries for WeasyPrint on Windows. If the PDF logo appears blank, convert to PNG first.
- **Font not on Google Fonts**: If your brand font isn't on Google Fonts, enter a close alternative (e.g. "Montserrat" instead of a proprietary font). The fallback is always `Helvetica, Arial, sans-serif`.
- **Re-running**: Safe to run multiple times — it will overwrite the existing profile after confirmation.

## Output
- `company_profile.json` in the project root

## Next step
Run `workflows/generate_competitor_report.md` (the master workflow) or start with `discover_and_approve_competitors.md`.
