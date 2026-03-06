"""
Interactive wizard to set up (or update) your company profile and branding.

Run: python tools/setup_profile.py

This writes company_profile.json to the project root. Run once on first use,
or re-run anytime you want to update your company info or branding.
"""

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from tools.utils import PROFILE_PATH, load_profile, save_profile


# --------------------------------------------------------------------------- #
# Validation helpers
# --------------------------------------------------------------------------- #

def validate_hex(color: str) -> bool:
    return bool(re.match(r"^#[0-9A-Fa-f]{6}$", color.strip()))


def validate_url(url: str) -> bool:
    return url.strip().startswith(("http://", "https://"))


def validate_logo(path_str: str) -> tuple:
    """
    Validates logo file exists and is a supported format.
    Returns (absolute_path: Path, format: str) or raises ValueError.
    """
    path = Path(path_str.strip()).expanduser().resolve()
    if not path.exists():
        raise ValueError(f"File not found: {path}")
    ext = path.suffix.lower().lstrip(".")
    if ext not in ("png", "jpg", "jpeg", "svg"):
        raise ValueError(
            f"Unsupported format: .{ext}. Use PNG, JPG, or SVG."
        )
    fmt = "jpeg" if ext == "jpg" else ext
    return path, fmt


# --------------------------------------------------------------------------- #
# Prompt helpers
# --------------------------------------------------------------------------- #

def prompt(label: str, default: str = "", required: bool = True) -> str:
    """Prompt the user for input, showing a default value if available."""
    display = f" [{default}]" if default else ""
    while True:
        val = input(f"  {label}{display}: ").strip()
        if not val and default:
            return default
        if val or not required:
            return val
        print("    [!] This field is required.")


def prompt_hex(label: str, default: str = "") -> str:
    display = f" [{default}]" if default else ""
    while True:
        val = input(f"  {label}{display}: ").strip()
        if not val and default:
            return default
        if not val.startswith("#"):
            val = "#" + val
        if validate_hex(val):
            return val.upper()
        print("    [!] Enter a valid hex color like #1A3C5E")


# --------------------------------------------------------------------------- #
# Main wizard
# --------------------------------------------------------------------------- #

def main():
    print("\n" + "=" * 55)
    print("  Competitor Analysis — Company Profile Setup")
    print("=" * 55)

    # Load existing profile as defaults if it exists
    existing = {}
    if PROFILE_PATH.exists():
        try:
            existing = load_profile()
            print("\n  [INFO] Existing profile found. Press Enter to keep current values.\n")
        except Exception:
            pass

    ec = existing.get("company", {})
    eb = existing.get("branding", {})
    ec_colors = eb.get("colors", {})
    ec_fonts = eb.get("fonts", {})

    # ---- Company info ----
    print("  --- Company Info ---\n")
    name = prompt("Company name", ec.get("name", ""))
    description = prompt("What does your company do? (1–2 sentences)", ec.get("description", ""))
    industry = prompt("Industry / niche", ec.get("industry", ""))
    url = ""
    while True:
        url = prompt("Website URL (https://...)", ec.get("url", ""))
        if validate_url(url):
            break
        print("    [!] URL must start with http:// or https://")

    # ---- Branding ----
    print("\n  --- Branding ---\n")

    logo_path = None
    logo_format = None
    existing_logo = eb.get("logo_path", "")
    while True:
        raw = prompt("Logo file path (PNG, JPG, or SVG)", existing_logo)
        try:
            logo_path, logo_format = validate_logo(raw)
            print(f"    [OK] Found {logo_path.name} ({logo_format.upper()})")
            if logo_format == "svg":
                print("    [NOTE] SVG logos work but may need cairo/librsvg installed for WeasyPrint.")
            break
        except ValueError as e:
            print(f"    [!] {e}")

    print()
    primary    = prompt_hex("Primary color hex   ", ec_colors.get("primary", "#1A3C5E"))
    secondary  = prompt_hex("Secondary color hex ", ec_colors.get("secondary", "#F4A820"))
    accent     = prompt_hex("Accent color hex    ", ec_colors.get("accent", "#2ECC71"))
    bg         = prompt_hex("Background color hex", ec_colors.get("background", "#FFFFFF"))
    text_dark  = prompt_hex("Text (dark) hex     ", ec_colors.get("text", "#1A1A1A"))
    text_light = prompt_hex("Text (light) hex    ", ec_colors.get("text_light", "#666666"))

    print()
    heading_font = prompt("Heading font name (e.g. Inter, Montserrat)", ec_fonts.get("heading", "Inter"))
    body_font    = prompt("Body font name    (e.g. Inter, Open Sans)", ec_fonts.get("body", "Inter"))
    print(f"    [NOTE] Fonts will be loaded via Google Fonts. Fallback: Helvetica, Arial, sans-serif")

    # ---- Summary ----
    print("\n  --- Summary ---\n")
    print(f"  Company     : {name}")
    print(f"  Industry    : {industry}")
    print(f"  URL         : {url}")
    print(f"  Logo        : {logo_path} ({logo_format.upper()})")
    print(f"  Colors      : primary={primary}  secondary={secondary}  accent={accent}")
    print(f"              : bg={bg}  text={text_dark}  text_light={text_light}")
    print(f"  Fonts       : {heading_font} / {body_font}")

    confirm = input("\n  Save to company_profile.json? [Y/n]: ").strip().lower()
    if confirm in ("n", "no"):
        print("  [CANCELLED] Profile not saved.")
        return

    profile = {
        "company": {
            "name": name,
            "description": description,
            "industry": industry,
            "url": url,
        },
        "branding": {
            "logo_path": str(logo_path),
            "logo_format": logo_format,
            "colors": {
                "primary": primary,
                "secondary": secondary,
                "accent": accent,
                "background": bg,
                "text": text_dark,
                "text_light": text_light,
            },
            "fonts": {
                "heading": heading_font,
                "body": body_font,
                "fallback": "Helvetica, Arial, sans-serif",
            },
        },
    }

    save_profile(profile)
    print(f"\n  [OK] Profile saved to {PROFILE_PATH}\n")


if __name__ == "__main__":
    main()
