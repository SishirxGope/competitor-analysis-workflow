"""
Generate a branded PDF competitor analysis report using ReportLab.
(Pure Python — no system libraries required, works on Windows out of the box.)

Run: python tools/generate_report.py
     python tools/generate_report.py --output /path/to/output.pdf

Reads:
  - company_profile.json  (branding: logo, colors, fonts)
  - .tmp/competitors_approved.json  (competitor list)
  - .tmp/analysis/{slug}_analysis.json  (one per competitor)

Writes:
  - .tmp/report/competitor_analysis_YYYY-MM-DD.pdf
"""

import argparse
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from tools.utils import TMP_PATH, get_analysis_path, load_json, load_profile

try:
    from reportlab.lib import colors as rl_colors
    from reportlab.lib.colors import HexColor
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        BaseDocTemplate, Frame, HRFlowable, Image, PageBreak, PageTemplate,
        Paragraph, Spacer, Table, TableStyle
    )
    from reportlab.platypus.flowables import KeepTogether
except ImportError:
    print("[ERROR] reportlab not installed. Run: pip install reportlab")
    sys.exit(1)


# --------------------------------------------------------------------------- #
# Brand helpers
# --------------------------------------------------------------------------- #

def hex_color(hex_str: str, fallback="#000000"):
    try:
        return HexColor(hex_str)
    except Exception:
        return HexColor(fallback)


class Brand:
    def __init__(self, profile: dict):
        c = profile["branding"]["colors"]
        self.primary    = hex_color(c.get("primary",    "#1B2A4A"))
        self.secondary  = hex_color(c.get("secondary",  "#FF6B35"))
        self.accent     = hex_color(c.get("accent",     "#00C896"))
        self.bg         = hex_color(c.get("background", "#FFFFFF"))
        self.text       = hex_color(c.get("text",       "#1A1A1A"))
        self.text_light = hex_color(c.get("text_light", "#6B7280"))

        self.logo_path   = profile["branding"].get("logo_path", "")
        self.logo_format = profile["branding"].get("logo_format", "png")
        self.company     = profile["company"]

        # Styles
        self.heading_font = "Helvetica-Bold"
        self.body_font    = "Helvetica"


# --------------------------------------------------------------------------- #
# Paragraph styles factory
# --------------------------------------------------------------------------- #

def make_styles(brand: Brand) -> dict:
    def ps(name, **kwargs) -> ParagraphStyle:
        return ParagraphStyle(name, **kwargs)

    return {
        "h1": ps("h1",
            fontName=brand.heading_font, fontSize=20, textColor=brand.primary,
            spaceAfter=4*mm, leading=24),
        "h2": ps("h2",
            fontName=brand.heading_font, fontSize=14, textColor=brand.primary,
            spaceBefore=6*mm, spaceAfter=3*mm, leading=18),
        "h3": ps("h3",
            fontName=brand.heading_font, fontSize=11, textColor=brand.primary,
            spaceBefore=4*mm, spaceAfter=2*mm, leading=14),
        "h4": ps("h4",
            fontName=brand.heading_font, fontSize=9, textColor=brand.text_light,
            spaceBefore=2*mm, spaceAfter=1.5*mm, leading=12),
        "body": ps("body",
            fontName=brand.body_font, fontSize=9.5, textColor=brand.text,
            spaceAfter=2*mm, leading=14),
        "body_sm": ps("body_sm",
            fontName=brand.body_font, fontSize=8.5, textColor=brand.text,
            spaceAfter=1.5*mm, leading=12),
        "muted": ps("muted",
            fontName=brand.body_font, fontSize=8, textColor=brand.text_light,
            leading=11),
        "bullet": ps("bullet",
            fontName=brand.body_font, fontSize=9, textColor=brand.text,
            spaceAfter=1*mm, leading=13, leftIndent=8*mm, firstLineIndent=-4*mm),
        "cover_title": ps("cover_title",
            fontName=brand.heading_font, fontSize=30, textColor=rl_colors.white,
            alignment=TA_CENTER, leading=36, spaceAfter=4*mm),
        "cover_sub": ps("cover_sub",
            fontName=brand.body_font, fontSize=13, textColor=HexColor("#CCCCCC"),
            alignment=TA_CENTER, leading=18),
        "cover_meta": ps("cover_meta",
            fontName=brand.body_font, fontSize=9, textColor=HexColor("#999999"),
            alignment=TA_CENTER, leading=13),
        "badge": ps("badge",
            fontName=brand.heading_font, fontSize=8, leading=10),
        "label": ps("label",
            fontName=brand.heading_font, fontSize=8.5, textColor=brand.text_light,
            leading=11),
    }


# --------------------------------------------------------------------------- #
# Page template (footer on every page except cover)
# --------------------------------------------------------------------------- #

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN
FOOTER_H = 12 * mm


class ReportTemplate(BaseDocTemplate):
    def __init__(self, filename, brand, report_date, **kwargs):
        BaseDocTemplate.__init__(self, filename, **kwargs)
        self.brand = brand
        self.report_date = report_date
        self._cover_done = False

        # Cover page: full page, no footer
        cover_frame = Frame(0, 0, PAGE_W, PAGE_H, leftPadding=0,
                            rightPadding=0, topPadding=0, bottomPadding=0)
        cover_template = PageTemplate(id="Cover", frames=[cover_frame],
                                      onPage=self._draw_cover_bg)

        # Normal pages: content area + footer
        content_frame = Frame(MARGIN, FOOTER_H + 6*mm, CONTENT_W,
                              PAGE_H - MARGIN - FOOTER_H - 6*mm,
                              leftPadding=0, rightPadding=0,
                              topPadding=4*mm, bottomPadding=0)
        normal_template = PageTemplate(id="Normal", frames=[content_frame],
                                       onPage=self._draw_footer)

        self.addPageTemplates([cover_template, normal_template])

    def _draw_cover_bg(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(self.brand.primary)
        canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        canvas.restoreState()

    def _draw_footer(self, canvas, doc):
        canvas.saveState()
        b = self.brand

        # Footer rule line
        canvas.setStrokeColor(b.secondary)
        canvas.setLineWidth(1.5)
        canvas.line(MARGIN, FOOTER_H, PAGE_W - MARGIN, FOOTER_H)

        y = FOOTER_H - 5*mm

        # Logo or company name (left)
        if b.logo_path and Path(b.logo_path).exists():
            try:
                canvas.drawImage(b.logo_path, MARGIN, y - 2*mm,
                                 width=22*mm, height=7*mm,
                                 preserveAspectRatio=True, anchor='sw')
            except Exception:
                canvas.setFont("Helvetica-Bold", 7)
                canvas.setFillColor(b.text_light)
                canvas.drawString(MARGIN, y, b.company.get("name", ""))
        else:
            canvas.setFont("Helvetica-Bold", 7)
            canvas.setFillColor(b.text_light)
            canvas.drawString(MARGIN, y, b.company.get("name", ""))

        # Page number (centre)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(b.text_light)
        page_text = f"Page {doc.page}"
        canvas.drawCentredString(PAGE_W / 2, y, page_text)

        # Date (right)
        canvas.drawRightString(PAGE_W - MARGIN, y, self.report_date)

        canvas.restoreState()


# --------------------------------------------------------------------------- #
# Content builders
# --------------------------------------------------------------------------- #

def logo_flowable(brand: Brand, width=40*mm, height=16*mm):
    """Return a logo Image flowable, or None if unavailable."""
    if brand.logo_path and Path(brand.logo_path).exists():
        try:
            return Image(brand.logo_path, width=width, height=height,
                         kind='proportional')
        except Exception:
            pass
    return None


def colored_rule(brand: Brand, width=CONTENT_W, thickness=3):
    return HRFlowable(width=width, thickness=thickness,
                      color=brand.secondary, spaceAfter=4*mm)


def section_rule(brand: Brand):
    return HRFlowable(width=CONTENT_W, thickness=0.5,
                      color=brand.text_light, spaceAfter=2*mm)


def bullet_list(items: list, styles: dict, brand: Brand) -> list:
    """Convert a list of strings to bullet Paragraph flowables."""
    if not items:
        return [Paragraph("No data available.", styles["muted"])]
    out = []
    for item in items:
        out.append(Paragraph(f"• {item}", styles["bullet"]))
    return out


def kv_table(pairs: list, brand: Brand, styles: dict) -> Table:
    """Build a 2-column key-value table (label | value)."""
    data = []
    for label, value in pairs:
        data.append([
            Paragraph(label, styles["label"]),
            Paragraph(str(value) if value is not None else "—", styles["body_sm"]),
        ])
    t = Table(data, colWidths=[30*mm, CONTENT_W/2 - 30*mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 1.5*mm),
        ("TOPPADDING", (0,0), (-1,-1), 1*mm),
    ]))
    return t


def two_col_table(left_content: list, right_content: list) -> Table:
    """Two equal-width columns side by side."""
    col_w = (CONTENT_W - 5*mm) / 2
    t = Table([[left_content, right_content]], colWidths=[col_w, col_w],
              spaceBefore=2*mm, spaceAfter=2*mm)
    t.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("INNERGRID", (0,0), (-1,-1), 0, rl_colors.white),
    ]))
    return t


def card_table(content: list, brand: Brand, bg=None) -> Table:
    """Wrap content in a light-background card."""
    bg = bg or HexColor("#F8F8F8")
    t = Table([[content]], colWidths=[CONTENT_W],
              spaceBefore=1.5*mm, spaceAfter=1.5*mm)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), bg),
        ("BOX", (0,0), (-1,-1), 0.5, HexColor("#E0E0E0")),
        ("LEFTPADDING", (0,0), (-1,-1), 4*mm),
        ("RIGHTPADDING", (0,0), (-1,-1), 4*mm),
        ("TOPPADDING", (0,0), (-1,-1), 3*mm),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3*mm),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    return t


def threat_badge_text(threat_level: str, brand: Brand) -> str:
    """Return coloured HTML span for threat level."""
    colors_map = {
        "high":   "#C0392B",
        "medium": "#D68910",
        "low":    "#1E8449",
    }
    col = colors_map.get((threat_level or "").lower(), "#888888")
    label = (threat_level or "UNKNOWN").upper()
    return f'<font color="{col}"><b>{label} THREAT</b></font>'


# --------------------------------------------------------------------------- #
# Page builders
# --------------------------------------------------------------------------- #

def build_cover(brand: Brand, styles: dict, analyses: list) -> list:
    story = []
    # Vertical centering: push content down from top
    story.append(Spacer(PAGE_W, PAGE_H * 0.22))

    # Logo
    logo = logo_flowable(brand, width=50*mm, height=20*mm)
    if logo:
        logo_tbl = Table([[logo]], colWidths=[PAGE_W])
        logo_tbl.setStyle(TableStyle([("ALIGN", (0,0), (-1,-1), "CENTER")]))
        story.append(logo_tbl)
        story.append(Spacer(1, 10*mm))

    # Title
    story.append(Paragraph("Competitor Analysis", styles["cover_title"]))

    # Accent bar (orange line) — simulated with a table cell
    accent_tbl = Table([[""]], colWidths=[20*mm], rowHeights=[1.5*mm])
    accent_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), brand.secondary),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
    ]))
    center_tbl = Table([[accent_tbl]], colWidths=[PAGE_W])
    center_tbl.setStyle(TableStyle([
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
        ("TOPPADDING", (0,0), (-1,-1), 3*mm),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3*mm),
    ]))
    story.append(center_tbl)

    # Company name & industry
    company = brand.company
    story.append(Paragraph(company.get("name", ""), styles["cover_sub"]))
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(company.get("industry", ""), styles["cover_sub"]))

    # Meta
    story.append(Spacer(1, 16*mm))
    n = len(analyses)
    story.append(Paragraph(
        f"Report Date: {date.today().isoformat()}   ·   "
        f"{n} Competitor{'s' if n != 1 else ''} Analysed",
        styles["cover_meta"]
    ))

    return story


def build_exec_summary(analyses: list, brand: Brand, styles: dict) -> list:
    story = [PageBreak()]
    story.append(Paragraph("Executive Summary", styles["h1"]))
    story.append(colored_rule(brand))

    company_name = brand.company.get("name", "your company")
    story.append(Paragraph(
        f"This report covers <b>{len(analyses)} competitor{'s' if len(analyses)!=1 else ''}</b> "
        f"in the <b>{brand.company.get('industry','')}</b> space. "
        f"It identifies key threats and strategic opportunities for <b>{company_name}</b>.",
        styles["body"]
    ))
    story.append(Spacer(1, 4*mm))

    # Threat summary table
    threat_rows = [
        [Paragraph("<b>Competitor</b>", styles["label"]),
         Paragraph("<b>Threat Level</b>", styles["label"]),
         Paragraph("<b>Customer Rating</b>", styles["label"]),
         Paragraph("<b>Pricing Model</b>", styles["label"])],
    ]
    for a in analyses:
        threat = (a.get("threat_level") or "unknown").lower()
        threat_colors = {"high": "#C0392B", "medium": "#D68910", "low": "#1E8449"}
        tcol = threat_colors.get(threat, "#888888")
        rating = (a.get("customer_sentiment") or {}).get("overall_rating")
        pricing = ((a.get("pricing") or {}).get("pricing_model") or "unknown").capitalize()
        threat_rows.append([
            Paragraph(a.get("competitor_name", ""), styles["body_sm"]),
            Paragraph(f'<font color="{tcol}"><b>{threat.upper()}</b></font>', styles["body_sm"]),
            Paragraph(f"{rating:.1f}/5" if rating else "—", styles["body_sm"]),
            Paragraph(pricing, styles["body_sm"]),
        ])

    col_w = CONTENT_W / 4
    threat_table = Table(threat_rows, colWidths=[col_w]*4, spaceBefore=2*mm, spaceAfter=4*mm)
    threat_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), brand.primary),
        ("TEXTCOLOR", (0,0), (-1,0), rl_colors.white),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [HexColor("#F8F8F8"), rl_colors.white]),
        ("GRID", (0,0), (-1,-1), 0.4, HexColor("#DDDDDD")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 2*mm),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2*mm),
        ("LEFTPADDING", (0,0), (-1,-1), 3*mm),
        ("RIGHTPADDING", (0,0), (-1,-1), 3*mm),
    ]))
    story.append(threat_table)

    # Top opportunities across all competitors
    story.append(Paragraph("Top Opportunities for " + company_name, styles["h3"]))
    all_opps = []
    for a in analyses:
        for opp in (a.get("opportunities_for_us") or [])[:2]:
            all_opps.append((opp, a.get("competitor_name", "")))

    opp_rows = []
    for opp, source in all_opps[:6]:
        opp_rows.append([
            Paragraph(f"• {opp}", styles["body_sm"]),
            Paragraph(f"via {source}", styles["muted"]),
        ])

    if opp_rows:
        opp_table = Table(opp_rows, colWidths=[CONTENT_W * 0.75, CONTENT_W * 0.25],
                          spaceBefore=2*mm)
        opp_table.setStyle(TableStyle([
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING", (0,0), (-1,-1), 2*mm),
            ("BOTTOMPADDING", (0,0), (-1,-1), 2*mm),
            ("TOPPADDING", (0,0), (-1,-1), 1.5*mm),
            ("ROWBACKGROUNDS", (0,0), (-1,-1), [HexColor("#F0FDF4"), rl_colors.white]),
            ("LINEBELOW", (0,0), (-1,-1), 0.3, HexColor("#DDDDDD")),
        ]))
        story.append(opp_table)
    else:
        story.append(Paragraph("See per-competitor sections for opportunities.", styles["muted"]))

    return story


def build_competitor_section(a: dict, brand: Brand, styles: dict) -> list:
    story = [PageBreak()]

    # Header
    name = a.get("competitor_name", "Competitor")
    url = a.get("competitor_url", "")
    threat = (a.get("threat_level") or "unknown").lower()

    header_data = [[
        [Paragraph(name, styles["h1"]),
         Paragraph(url, styles["muted"])],
        [Paragraph(threat_badge_text(threat, brand), styles["badge"])],
    ]]
    header_table = Table(header_data, colWidths=[CONTENT_W * 0.75, CONTENT_W * 0.25])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ALIGN", (1,0), (1,-1), "RIGHT"),
        ("TOPPADDING", (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2*mm),
        ("LINEBELOW", (0,0), (-1,-1), 2, brand.primary),
    ]))
    story.append(header_table)

    # 1. Positioning & Messaging
    story.append(Paragraph("Messaging & Positioning", styles["h2"]))
    pos = a.get("positioning") or {}
    story.append(card_table([
        Paragraph("<b>Value Proposition</b>", styles["label"]),
        Paragraph(pos.get("primary_value_prop") or "—", styles["body"]),
    ], brand))

    left_pos = [
        Paragraph("<b>Target Audience</b>", styles["label"]),
        Paragraph(pos.get("target_audience") or "—", styles["body_sm"]),
    ]
    right_pos = [
        Paragraph("<b>Tone & Style</b>", styles["label"]),
        Paragraph((pos.get("tone") or "—").capitalize(), styles["body_sm"]),
    ]
    story.append(two_col_table(left_pos, right_pos))

    diffs = pos.get("key_differentiators") or []
    if diffs:
        story.append(Paragraph("<b>Key Differentiators They Emphasise</b>", styles["label"]))
        story.extend(bullet_list(diffs, styles, brand))

    # 2. Pricing
    story.append(Paragraph("Pricing", styles["h2"]))
    p = a.get("pricing") or {}
    free_tier_val = p.get("free_tier")
    free_tier = "Yes" if free_tier_val is True else ("No" if free_tier_val is False else "Unknown")
    story.append(Paragraph(p.get("summary") or "No pricing data available.", styles["body"]))
    story.append(kv_table([
        ("Model", (p.get("pricing_model") or "unknown").capitalize()),
        ("Free Tier", free_tier),
        ("Transparency", (p.get("pricing_transparency") or "—").capitalize()),
    ], brand, styles))
    signals = p.get("price_signals") or []
    if signals:
        story.append(Paragraph("<b>Price Signals Found</b>", styles["label"]))
        story.extend(bullet_list(signals[:6], styles, brand))

    # 3. Customer Sentiment
    story.append(Paragraph("Customer Sentiment", styles["h2"]))
    cs = a.get("customer_sentiment") or {}
    rating = cs.get("overall_rating")
    sentiment_text = (cs.get("sentiment") or "unknown").capitalize()
    volume = (cs.get("review_volume") or "unknown").capitalize()

    rating_str = f"{rating:.1f}/5" if rating else "Not available"
    left_cs = [
        Paragraph("<b>Overview</b>", styles["label"]),
        Paragraph(f"Rating: {rating_str}", styles["body_sm"]),
        Paragraph(f"Sentiment: {sentiment_text}", styles["body_sm"]),
        Paragraph(f"Volume: {volume}", styles["body_sm"]),
    ]
    praise = cs.get("top_praise") or []
    right_cs = [Paragraph("<b>What Customers Love</b>", styles["label"])]
    right_cs.extend(bullet_list(praise, styles, brand) if praise
                    else [Paragraph("No data.", styles["muted"])])
    story.append(two_col_table(left_cs, right_cs))

    complaints = cs.get("top_complaints") or []
    if complaints:
        story.append(Paragraph("<b>Common Complaints</b>", styles["label"]))
        story.extend(bullet_list(complaints, styles, brand))

    # 4. SEO & Content
    story.append(Paragraph("SEO & Content Strategy", styles["h2"]))
    seo = a.get("seo_and_content") or {}
    content_inv = (seo.get("content_investment") or "unknown").capitalize()
    blog = "Active blog" if seo.get("blog_presence") else ("No blog found" if seo.get("blog_presence") is False else "Unknown")
    comparison = "Yes — targets comparison keywords" if seo.get("comparison_targeting") else (
        "No" if seo.get("comparison_targeting") is False else "Unknown")
    themes = seo.get("content_themes") or []

    left_seo = [
        Paragraph("<b>Content Investment</b>", styles["label"]),
        Paragraph(f"Level: {content_inv}", styles["body_sm"]),
        Paragraph(f"Blog: {blog}", styles["body_sm"]),
        Paragraph(f"Comparison pages: {comparison}", styles["body_sm"]),
    ]
    right_seo = [Paragraph("<b>Content Themes</b>", styles["label"])]
    right_seo.extend(bullet_list(themes, styles, brand) if themes
                     else [Paragraph("No data.", styles["muted"])])
    story.append(two_col_table(left_seo, right_seo))

    # 5. SWOT snapshot
    story.append(Paragraph("SWOT Snapshot", styles["h2"]))
    strengths = a.get("strengths") or []
    weaknesses = a.get("weaknesses") or []

    left_swot = [Paragraph("<b>Strengths</b>", styles["label"])]
    left_swot.extend(bullet_list(strengths, styles, brand) if strengths
                     else [Paragraph("No data.", styles["muted"])])

    right_swot = [Paragraph("<b>Weaknesses / Gaps</b>", styles["label"])]
    right_swot.extend(bullet_list(weaknesses, styles, brand) if weaknesses
                      else [Paragraph("No data.", styles["muted"])])
    story.append(two_col_table(left_swot, right_swot))

    opps = a.get("opportunities_for_us") or []
    if opps:
        story.append(Paragraph("<b>Opportunities for " + brand.company.get("name", "Your Company") + "</b>",
                               styles["label"]))
        opp_items = bullet_list(opps, styles, brand)
        story.append(card_table(opp_items, brand, bg=HexColor("#F0FDF4")))

    # Threat reasoning
    reasoning = a.get("threat_reasoning", "")
    if reasoning:
        story.append(Spacer(1, 2*mm))
        story.append(section_rule(brand))
        story.append(Paragraph(
            f"<b>Threat assessment:</b> {reasoning}",
            styles["muted"]
        ))

    return story


def build_opportunities_section(analyses: list, brand: Brand, styles: dict) -> list:
    story = [PageBreak()]
    company_name = brand.company.get("name", "Your Company")
    story.append(Paragraph(f"Strategic Opportunities for {company_name}", styles["h1"]))
    story.append(colored_rule(brand))
    story.append(Paragraph(
        f"Synthesised from across all {len(analyses)} competitor{'s' if len(analyses)!=1 else ''}, "
        f"these are the highest-priority areas where {company_name} can gain ground.",
        styles["body"]
    ))
    story.append(Spacer(1, 3*mm))

    all_opps = []
    for a in analyses:
        for opp in (a.get("opportunities_for_us") or []):
            all_opps.append((opp, a.get("competitor_name", "")))

    if all_opps:
        for opp, source in all_opps:
            block = card_table([
                Paragraph(opp, styles["body"]),
                Paragraph(f"Identified from: {source}", styles["muted"]),
            ], brand, bg=HexColor("#F7FDF9"))
            story.append(block)
    else:
        story.append(Paragraph("No specific opportunities identified.", styles["muted"]))

    story.append(Spacer(1, 8*mm))
    story.append(section_rule(brand))
    story.append(Paragraph(
        "Research was conducted using automated web scraping and search analysis. "
        "Data reflects publicly available information at the time of the report. "
        "This report is for internal strategic planning purposes.",
        styles["muted"]
    ))

    return story


# --------------------------------------------------------------------------- #
# Main build function
# --------------------------------------------------------------------------- #

def build_report(profile: dict, analyses: list, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    brand = Brand(profile)
    styles = make_styles(brand)
    report_date = date.today().isoformat()

    doc = ReportTemplate(
        str(output_path),
        brand=brand,
        report_date=report_date,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=FOOTER_H + 6*mm,
    )

    story = []

    # Cover (on Cover page template)
    story.extend(build_cover(brand, styles, analyses))

    # Switch to Normal template after cover
    from reportlab.platypus import NextPageTemplate
    story.append(NextPageTemplate("Normal"))
    story.append(PageBreak())

    # Executive summary
    story.extend(build_exec_summary(analyses, brand, styles))

    # Per-competitor sections
    for analysis in analyses:
        story.extend(build_competitor_section(analysis, brand, styles))

    # Final opportunities section
    story.extend(build_opportunities_section(analyses, brand, styles))

    print("  Generating PDF...")
    doc.build(story)


# --------------------------------------------------------------------------- #
# Main entry point
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate branded competitor analysis PDF")
    parser.add_argument("--output", "-o", default=None,
                        help="Output PDF path (default: .tmp/report/competitor_analysis_YYYY-MM-DD.pdf)")
    args = parser.parse_args()

    report_date = date.today().isoformat()
    if args.output:
        output_path = Path(args.output).resolve()
    else:
        output_path = TMP_PATH / "report" / f"competitor_analysis_{report_date}.pdf"

    print("\n  Loading company profile...")
    profile = load_profile()

    approved_path = TMP_PATH / "competitors_approved.json"
    if not approved_path.exists():
        print("[ERROR] No approved competitors found. Run discover_competitors.py first.")
        sys.exit(1)

    approved = load_json(approved_path)
    competitor_list = approved.get("competitors", [])
    if not competitor_list:
        print("[ERROR] Approved competitors list is empty.")
        sys.exit(1)

    analyses = []
    missing = []
    for c in competitor_list:
        slug = c["slug"]
        path = get_analysis_path(slug)
        if path.exists():
            analyses.append(load_json(path))
            print(f"  [OK] Loaded analysis: {c['name']}")
        else:
            missing.append(c["name"])
            print(f"  [WARN] No analysis for: {c['name']} (run analyze_competitor.py --competitor {slug})")

    if not analyses:
        print("\n[ERROR] No analysis files found.")
        sys.exit(1)

    if missing:
        print(f"\n  [NOTE] {len(missing)} competitor(s) excluded (no analysis): {', '.join(missing)}")
        confirm = input("  Continue with available analyses? [Y/n]: ").strip().lower()
        if confirm in ("n", "no"):
            sys.exit(0)

    print(f"\n  Building report for {len(analyses)} competitor(s)...")
    build_report(profile, analyses, output_path)

    size_kb = output_path.stat().st_size / 1024
    print(f"\n  [OK] Report saved to: {output_path}")
    print(f"       Size: {size_kb:.0f} KB\n")


if __name__ == "__main__":
    main()
