"""
Generate realistic demo data and produce a branded PDF - no API keys required.

Run: python tools/seed_demo_data.py

This creates mock competitor analysis data for a fictional project management SaaS
company (TaskFlow) competing against Monday.com, Asana, and ClickUp, then calls
generate_report.py to produce a branded PDF you can show to clients.

The demo uses the branding from your company_profile.json if it exists,
or creates a default profile with placeholder branding if it doesn't.

The PDF will be saved to: .tmp/report/DEMO_competitor_analysis.pdf
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from tools.utils import TMP_PATH, PROFILE_PATH, save_json, save_profile


# --------------------------------------------------------------------------- #
# Demo company profile (used only if company_profile.json doesn't exist)
# --------------------------------------------------------------------------- #

DEMO_PROFILE = {
    "company": {
        "name": "TaskFlow",
        "description": "A project management SaaS platform built for creative and marketing agencies, featuring client portals, time tracking, and automated reporting.",
        "industry": "Project Management SaaS",
        "url": "https://taskflow.io",
    },
    "branding": {
        "logo_path": "",  # No logo - report will use company name in text
        "logo_format": "png",
        "colors": {
            "primary":    "#1B2A4A",
            "secondary":  "#FF6B35",
            "accent":     "#00C896",
            "background": "#FFFFFF",
            "text":       "#1A1A1A",
            "text_light": "#6B7280",
        },
        "fonts": {
            "heading":  "Poppins",
            "body":     "Inter",
            "fallback": "Helvetica, Arial, sans-serif",
        },
    },
}


# --------------------------------------------------------------------------- #
# Demo competitor data (realistic, based on publicly available information)
# --------------------------------------------------------------------------- #

DEMO_COMPETITORS_APPROVED = {
    "approved_at": datetime.now(timezone.utc).isoformat(),
    "company_context": {
        "name": "TaskFlow",
        "industry": "Project Management SaaS",
    },
    "competitors": [
        {
            "name": "Monday.com",
            "url": "https://monday.com",
            "domain": "monday.com",
            "slug": "monday-com",
            "snippet": "Work OS that powers teams to run projects and workflows with confidence.",
            "manually_added": False,
        },
        {
            "name": "Asana",
            "url": "https://asana.com",
            "domain": "asana.com",
            "slug": "asana",
            "snippet": "Manage your team's work, projects, and tasks online.",
            "manually_added": False,
        },
        {
            "name": "ClickUp",
            "url": "https://clickup.com",
            "domain": "clickup.com",
            "slug": "clickup",
            "snippet": "One app to replace them all. Tasks, docs, goals, and chat.",
            "manually_added": False,
        },
    ],
}


# --------------------------------------------------------------------------- #
# Demo analysis JSONs (one per competitor)
# These mirror the schema produced by analyze_competitor.py
# --------------------------------------------------------------------------- #

DEMO_ANALYSES = [
    {
        "competitor_name": "Monday.com",
        "competitor_url": "https://monday.com",
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "positioning": {
            "primary_value_prop": "A flexible Work OS that lets teams build custom workflows, dashboards, and processes - without code.",
            "target_audience": "Mid-market and enterprise teams across industries, particularly operations, project management, and marketing.",
            "key_differentiators": [
                "Highly visual, no-code workflow builder",
                "Extensive integration ecosystem (200+ apps)",
                "Enterprise-grade security and compliance",
                "Industry-specific templates and solutions",
            ],
            "tone": "Energetic and visual-forward, enterprise-polished",
            "pricing_model": "per-user subscription",
        },
        "pricing": {
            "summary": "Four-tier pricing starting at $9/seat/month (Basic) up to Enterprise custom pricing. Minimum 3 seats on all paid plans.",
            "free_tier": True,
            "price_signals": [
                "Basic: $9/seat/month (min 3 seats)",
                "Standard: $12/seat/month",
                "Pro: $19/seat/month",
                "Enterprise: custom pricing",
                "Free plan: up to 2 seats",
            ],
            "pricing_transparency": "transparent",
        },
        "customer_sentiment": {
            "overall_rating": 4.6,
            "sentiment": "positive",
            "top_praise": [
                "Extremely visual and easy to understand at a glance",
                "Excellent automations save hours per week",
                "Onboarding and customer support consistently praised",
            ],
            "top_complaints": [
                "Gets expensive quickly as team grows",
                "Minimum 3-seat requirement frustrates small teams",
                "Can feel overwhelming for simple use cases",
            ],
            "review_volume": "high (>500)",
        },
        "seo_and_content": {
            "content_investment": "high",
            "blog_presence": True,
            "content_themes": [
                "Remote work and team collaboration",
                "Project management methodologies",
                "Industry-specific use cases (marketing, dev, construction)",
                "Product tutorials and feature highlights",
            ],
            "comparison_targeting": True,
        },
        "strengths": [
            "Strong brand recognition and massive marketing budget",
            "Widest range of templates and use-case solutions",
            "Best-in-class automation and integration capabilities",
            "Proven enterprise sales motion with dedicated account teams",
        ],
        "weaknesses": [
            "Minimum seat pricing locks out genuine small teams and solopreneurs",
            "Complexity can be a barrier - steep learning curve for non-technical users",
            "No built-in client portal or white-labelling for agencies",
            "Time tracking is basic compared to agency-focused tools",
        ],
        "opportunities_for_us": [
            "Target agencies frustrated by Monday's minimum seat requirements with a flexible per-project pricing model",
            "Offer a native client portal (Monday.com lacks this) as a key differentiator",
            "Position as the simpler, agency-specific alternative that doesn't require a dedicated ops person to set up",
            "Highlight built-in time tracking and invoicing that Monday.com users currently need third-party tools for",
        ],
        "threat_level": "high",
        "threat_reasoning": "Monday.com has the budget, brand, and market share to win any account we're both in. Their weakness is complexity and pricing for small agencies - that's our wedge.",
        "data_quality": "good",
    },
    {
        "competitor_name": "Asana",
        "competitor_url": "https://asana.com",
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "positioning": {
            "primary_value_prop": "Asana helps teams orchestrate their work - from daily tasks to strategic initiatives - so nothing falls through the cracks.",
            "target_audience": "Knowledge workers and cross-functional teams in mid-to-large organizations, with strong traction in tech, marketing, and operations.",
            "key_differentiators": [
                "Best-in-class task and dependency management",
                "Portfolio and goal tracking for executives",
                "Timeline (Gantt) view as a core feature",
                "Deep Slack and Google Workspace integrations",
            ],
            "tone": "Professional and productivity-focused, slightly formal",
            "pricing_model": "per-user subscription",
        },
        "pricing": {
            "summary": "Free plan for up to 10 users. Paid plans start at $10.99/user/month (Premium) up to Business at $24.99/user/month. Enterprise is custom.",
            "free_tier": True,
            "price_signals": [
                "Free: up to 10 users",
                "Premium: $10.99/user/month (billed annually)",
                "Business: $24.99/user/month",
                "Enterprise: custom",
            ],
            "pricing_transparency": "transparent",
        },
        "customer_sentiment": {
            "overall_rating": 4.3,
            "sentiment": "positive",
            "top_praise": [
                "Excellent task management with subtasks and dependencies",
                "Timeline view is clean and powerful for planning",
                "Strong reporting and portfolio dashboards for management",
            ],
            "top_complaints": [
                "Limited customisation compared to more flexible competitors",
                "Mobile app is significantly weaker than desktop",
                "No native time tracking - requires an integration",
            ],
            "review_volume": "high (>500)",
        },
        "seo_and_content": {
            "content_investment": "high",
            "blog_presence": True,
            "content_themes": [
                "Work management and productivity frameworks",
                "Remote and async team collaboration",
                "Leadership and goal-setting (OKRs)",
                "Project management guides and templates",
            ],
            "comparison_targeting": True,
        },
        "strengths": [
            "Rock-solid task management trusted by Fortune 500 companies",
            "Strong free plan converts well for PLG motion",
            "Excellent integrations with existing enterprise toolchains",
            "Goal and portfolio tracking for executive visibility",
        ],
        "weaknesses": [
            "No native time tracking or invoicing for billable work",
            "No client-facing portal - everything must be shared via guest seats",
            "Less flexible than tools like Monday or ClickUp for non-standard workflows",
            "Guest/client seats consume paid plan allotments",
        ],
        "opportunities_for_us": [
            "Win agencies currently using Asana + Harvest/Toggl by consolidating time tracking natively",
            "Client portal feature directly addresses Asana's gap for agency-client collaboration",
            "Target Asana users on the free tier who hit the 10-user ceiling and need a more agency-friendly upgrade path",
        ],
        "threat_level": "medium",
        "threat_reasoning": "Asana is strong in enterprise accounts but less dominant in the agency segment due to lack of time tracking and client portal. Medium threat overall.",
        "data_quality": "good",
    },
    {
        "competitor_name": "ClickUp",
        "competitor_url": "https://clickup.com",
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "positioning": {
            "primary_value_prop": "One app to replace them all - ClickUp combines tasks, docs, goals, whiteboards, and chat into a single platform.",
            "target_audience": "Tech-savvy teams and startups looking to consolidate their tool stack. Strong among developers, product teams, and power users.",
            "key_differentiators": [
                "Extremely feature-rich - tasks, docs, goals, whiteboards, chat, dashboards",
                "Highly customisable views and workflows",
                "Aggressive free tier with most features included",
                "Frequent product updates and active community",
            ],
            "tone": "Bold and irreverent, startup energy, heavy on product-led growth",
            "pricing_model": "freemium subscription",
        },
        "pricing": {
            "summary": "Very generous free plan. Unlimited plan at $7/user/month is the main paid tier. Business at $12/user/month. Enterprise custom. Most value at the Unlimited tier.",
            "free_tier": True,
            "price_signals": [
                "Free: unlimited tasks and members",
                "Unlimited: $7/user/month",
                "Business: $12/user/month",
                "Business Plus: $19/user/month",
                "Enterprise: custom",
            ],
            "pricing_transparency": "transparent",
        },
        "customer_sentiment": {
            "overall_rating": 4.1,
            "sentiment": "mixed",
            "top_praise": [
                "Incredible value - most features available on the free plan",
                "Highly customisable to fit any workflow or team structure",
                "Active development team ships features fast",
            ],
            "top_complaints": [
                "Can be overwhelming - too many features with no clear starting point",
                "Performance issues reported with large workspaces",
                "Quality of features sometimes compromised by quantity",
            ],
            "review_volume": "high (>500)",
        },
        "seo_and_content": {
            "content_investment": "high",
            "blog_presence": True,
            "content_themes": [
                "Productivity hacks and team efficiency",
                "Competitor comparison content ('ClickUp vs Asana', etc.)",
                "Remote work and async collaboration",
                "Startup and tech team workflows",
            ],
            "comparison_targeting": True,
        },
        "strengths": [
            "Most aggressive free tier in the category - very hard to compete on price",
            "Broadest feature set - appeals to teams wanting to consolidate tools",
            "Strong PLG motion and viral community growth",
            "Frequent updates signal active investment in the product",
        ],
        "weaknesses": [
            "Known for feature bloat - reliability complaints are common",
            "Not designed specifically for agencies - client management is an afterthought",
            "Overwhelming for non-technical users or small teams",
            "Support quality decreases at lower price tiers",
        ],
        "opportunities_for_us": [
            "Target ClickUp users who are overwhelmed by complexity - position as the focused, agency-first alternative",
            "Highlight stability and reliability vs ClickUp's performance complaints",
            "Agencies with clients will prefer a tool with proper client portals over ClickUp's generic guest access",
            "ClickUp's broad focus means no industry-specific features for agencies - own that vertical",
        ],
        "threat_level": "medium",
        "threat_reasoning": "ClickUp's pricing is extremely aggressive and their free tier is hard to beat. However, their complexity and lack of agency-specific features create a clear opening.",
        "data_quality": "good",
    },
]


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main():
    print("\n" + "=" * 60)
    print("  Demo Data Generator - Competitor Analysis")
    print("=" * 60)

    # Decide on profile: use existing or create demo
    if PROFILE_PATH.exists():
        print(f"\n  [OK] Using existing company profile: {PROFILE_PATH}")
        print("       (Demo competitor data will be generated against your company)")
    else:
        print(f"\n  [INFO] No company_profile.json found.")
        print("         Creating a demo profile (fictional company: TaskFlow)")
        save_profile(DEMO_PROFILE)
        print(f"  [OK] Demo profile saved to {PROFILE_PATH}")
        print("       Run 'python tools/setup_profile.py' later to replace with your real branding.")

    # Seed competitors_approved.json
    approved_path = TMP_PATH / "competitors_approved.json"
    save_json(approved_path, DEMO_COMPETITORS_APPROVED)
    print(f"\n  [OK] Seeded competitors list: {approved_path}")

    # Seed analysis files
    print("\n  Seeding competitor analysis files...")
    for analysis in DEMO_ANALYSES:
        slug = analysis["competitor_url"].replace("https://", "").replace(".", "-").replace("/", "")
        # Match slug to the approved list
        matching = next(
            (c for c in DEMO_COMPETITORS_APPROVED["competitors"] if c["name"] == analysis["competitor_name"]),
            None
        )
        if matching:
            slug = matching["slug"]

        out_path = TMP_PATH / "analysis" / f"{slug}_analysis.json"
        save_json(out_path, analysis)
        print(f"    [OK] {analysis['competitor_name']} -> {out_path}")

    print("\n  All demo data seeded. Generating PDF report...")
    print("  " + "-" * 50)

    # Run the report generator
    import subprocess
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "generate_report.py"),
         "--output", str(TMP_PATH / "report" / "DEMO_competitor_analysis.pdf")],
        cwd=str(ROOT),
    )

    if result.returncode == 0:
        pdf_path = TMP_PATH / "report" / "DEMO_competitor_analysis.pdf"
        print(f"\n  {'='*55}")
        print(f"  DEMO REPORT READY")
        print(f"  {'='*55}")
        print(f"  PDF: {pdf_path}")
        print(f"\n  This demo shows the workflow output with:")
        print(f"    - 3 real competitors (Monday.com, Asana, ClickUp)")
        print(f"    - Full analysis: positioning, pricing, reviews, SEO")
        print(f"    - Executive summary with threat levels")
        print(f"    - Opportunities section")
        if not PROFILE_PATH.exists() or not __import__('json').load(open(PROFILE_PATH))['branding']['logo_path']:
            print(f"\n  TIP: To add your logo and branding, run:")
            print(f"       python tools/setup_profile.py")
            print(f"       Then re-run: python tools/seed_demo_data.py")
    else:
        print(f"\n  [ERROR] PDF generation failed. See error above.")
        print(f"  The demo data has been seeded to .tmp/ - you can retry with:")
        print(f"  python tools/generate_report.py")


if __name__ == "__main__":
    main()
