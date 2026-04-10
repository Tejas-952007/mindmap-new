"""
utils/report_generator.py
─────────────────────────
Drop-in replacement for the original fpdf2 version.

Public API (unchanged):
    generate_pdf(report_text: str, filename: str = "/tmp/student_report.pdf") -> str

Internally this version uses ReportLab to produce a professional,
white-background report with:
  • Clean bordered section cards  (no blue fills)
  • Mini stat cards with color-coded top-stripe
  • Horizontal bar chart
  • Radar / spider chart
  • Donut pie charts (stress, anxiety, wellness mix)
  • 30/60/90-day action plan table
  • Branded header + footer on every content page
"""

from __future__ import annotations
import math
import re
import datetime
from typing import List, Tuple

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether, PageBreak, Flowable,
)

# ─── Palette ──────────────────────────────────────────────────────────────────
ACCENT    = colors.HexColor("#4F46E5")   # indigo – borders & headings only
ACCENT_L  = colors.HexColor("#EEF2FF")  # very light indigo tint
SLATE     = colors.HexColor("#1E293B")
SLATE_MID = colors.HexColor("#64748B")
SLATE_L   = colors.HexColor("#F1F5F9")
BORDER    = colors.HexColor("#CBD5E1")
GREEN     = colors.HexColor("#16A34A")
GREEN_L   = colors.HexColor("#DCFCE7")
AMBER     = colors.HexColor("#D97706")
AMBER_L   = colors.HexColor("#FEF3C7")
RED       = colors.HexColor("#DC2626")
RED_L     = colors.HexColor("#FEE2E2")
WHITE     = colors.white
BLACK     = colors.HexColor("#0F172A")

_PIE_PALETTE = [
    colors.HexColor("#4F46E5"), colors.HexColor("#16A34A"),
    colors.HexColor("#D97706"), colors.HexColor("#DC2626"),
    colors.HexColor("#0D9488"), colors.HexColor("#7C3AED"),
]

PAGE_W, PAGE_H = A4


# ─── Style factory ────────────────────────────────────────────────────────────
def _mk(name: str, **kw) -> ParagraphStyle:
    base = dict(fontName="Helvetica", fontSize=9, textColor=SLATE,
                leading=13, spaceAfter=2)
    base.update(kw)
    return ParagraphStyle(name, **base)


_SEC_H  = _mk("sh",  fontName="Helvetica-Bold", fontSize=11, textColor=ACCENT,
               spaceBefore=8, spaceAfter=2, leading=15)
_SUB_H  = _mk("sbh", fontName="Helvetica-Bold", fontSize=8.5, textColor=SLATE,
               spaceBefore=3, spaceAfter=2)
_BODY   = _mk("bo",  fontSize=8.5, leading=13, alignment=TA_JUSTIFY)
_LBL    = _mk("lb",  fontName="Helvetica-Bold", fontSize=8,  textColor=SLATE_MID)
_VAL    = _mk("vl",  fontName="Helvetica-Bold", fontSize=8.5, textColor=BLACK)
_DISC   = _mk("di",  fontName="Helvetica-Oblique", fontSize=7,
               textColor=SLATE_MID, alignment=TA_CENTER, leading=11)

def _P(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)

def _rule(c=BORDER, t: float = 0.5) -> HRFlowable:
    return HRFlowable(width="100%", thickness=t, color=c, spaceAfter=3)


# ─── Custom Flowables ─────────────────────────────────────────────────────────

class _ScoreCard(Flowable):
    """Mini KPI card: colored top-stripe + big value + label."""

    def __init__(self, label: str, value_str: str, stripe_color,
                 w: float = 38 * mm, h: float = 22 * mm):
        super().__init__()
        self.label = label
        self.value_str = value_str
        self.stripe = stripe_color
        self.width = w
        self.height = h

    def draw(self):
        w, h = self.width, self.height
        # border
        self.canv.setStrokeColor(BORDER)
        self.canv.setLineWidth(0.8)
        self.canv.roundRect(0, 0, w, h, 3, fill=0, stroke=1)
        # top stripe
        self.canv.setFillColor(self.stripe)
        self.canv.roundRect(0, h - 3, w, 3, 2, fill=1, stroke=0)
        # value
        self.canv.setFont("Helvetica-Bold", 14)
        self.canv.setFillColor(self.stripe)
        self.canv.drawCentredString(w / 2, h * 0.40, self.value_str)
        # label
        self.canv.setFont("Helvetica", 6.5)
        self.canv.setFillColor(SLATE_MID)
        self.canv.drawCentredString(w / 2, h * 0.17, self.label)

    def wrap(self, aw, ah):
        return self.width, self.height


class _HBarChart(Flowable):
    """Horizontal bar chart – list of (label, value, max_val, color)."""

    def __init__(self, data: List[Tuple], w: float = 160 * mm, row_h: int = 16):
        super().__init__()
        self.data   = data
        self.width  = w
        self.height = row_h * len(data) + 6
        self.row_h  = row_h
        self.bar_x  = 102   # points reserved for label column

    def draw(self):
        bar_w = self.width - self.bar_x - 42
        for i, (label, val, mx, clr) in enumerate(self.data):
            y   = self.height - (i + 1) * self.row_h + 3
            pct = min(1.0, val / mx)

            self.canv.setFont("Helvetica", 8)
            self.canv.setFillColor(SLATE)
            self.canv.drawString(0, y + 3, label)

            self.canv.setFillColor(SLATE_L)
            self.canv.roundRect(self.bar_x, y + 1, bar_w, 9, 3, fill=1, stroke=0)

            fw = max(6, int(bar_w * pct))
            self.canv.setFillColor(clr)
            self.canv.roundRect(self.bar_x, y + 1, fw, 9, 3, fill=1, stroke=0)

            self.canv.setFont("Helvetica-Bold", 7.5)
            self.canv.setFillColor(SLATE)
            self.canv.drawString(self.bar_x + bar_w + 5, y + 3,
                                 f"{val:.0f}/{mx:.0f}")

    def wrap(self, aw, ah):
        return self.width, self.height


class _PieChart(Flowable):
    """Donut pie chart with right-side legend."""

    def __init__(self, data: List[Tuple[str, float]], title: str = "",
                 radius: float = 26 * mm, w: float = 160 * mm, h: float = 68 * mm):
        super().__init__()
        self.data   = data
        self.title  = title
        self.radius = radius
        self.width  = w
        self.height = h

    def draw(self):
        total  = sum(v for _, v in self.data) or 1
        cx, cy = self.radius + 6 * mm, self.height / 2
        start  = 90.0

        for i, (_, val) in enumerate(self.data):
            sweep = (val / total) * 360
            clr   = _PIE_PALETTE[i % len(_PIE_PALETTE)]
            self.canv.setFillColor(clr)
            self.canv.setStrokeColor(WHITE)
            self.canv.setLineWidth(1.5)
            self.canv.wedge(cx - self.radius, cy - self.radius,
                            cx + self.radius, cy + self.radius,
                            start, -sweep, fill=1, stroke=1)
            start -= sweep

        # donut hole
        self.canv.setFillColor(WHITE)
        self.canv.circle(cx, cy, self.radius * 0.50, fill=1, stroke=0)
        self.canv.setFont("Helvetica-Bold", 8)
        self.canv.setFillColor(SLATE)
        self.canv.drawCentredString(cx, cy + 2, self.title)

        # legend
        lx = cx + self.radius + 8 * mm
        ly = cy + (len(self.data) / 2) * 10 - 4
        for i, (label, val) in enumerate(self.data):
            clr = _PIE_PALETTE[i % len(_PIE_PALETTE)]
            pct = val / total * 100
            self.canv.setFillColor(clr)
            self.canv.roundRect(lx, ly - i * 11, 7, 7, 1, fill=1, stroke=0)
            self.canv.setFont("Helvetica", 7)
            self.canv.setFillColor(SLATE)
            self.canv.drawString(lx + 10, ly - i * 11 + 1,
                                 f"{label}  ({pct:.0f}%)")

    def wrap(self, aw, ah):
        return self.width, self.height


class _RadarChart(Flowable):
    """Spider / radar chart with inline score legend."""

    def __init__(self, data: List[Tuple[str, float]],
                 w: float = 160 * mm, h: float = 72 * mm):
        super().__init__()
        self.data   = data
        self.width  = w
        self.height = h

    def draw(self):
        n   = len(self.data)
        cx  = self.width * 0.38
        cy  = self.height / 2
        R   = min(cx, cy) - 8 * mm
        ang = [math.pi / 2 + 2 * math.pi * i / n for i in range(n)]

        for ring in (0.25, 0.5, 0.75, 1.0):
            pts = [(cx + R * ring * math.cos(a),
                    cy + R * ring * math.sin(a)) for a in ang]
            self.canv.setStrokeColor(BORDER)
            self.canv.setLineWidth(0.4)
            path = self.canv.beginPath()
            path.moveTo(*pts[0])
            for p in pts[1:]:
                path.lineTo(*p)
            path.close()
            self.canv.drawPath(path, stroke=1, fill=0)

        for a in ang:
            self.canv.setStrokeColor(BORDER)
            self.canv.setLineWidth(0.4)
            self.canv.line(cx, cy,
                           cx + R * math.cos(a), cy + R * math.sin(a))

        vals = [(v / 100) * R for _, v in self.data]
        pts  = [(cx + vals[i] * math.cos(ang[i]),
                 cy + vals[i] * math.sin(ang[i])) for i in range(n)]

        self.canv.setFillColor(colors.HexColor("#4F46E530"))
        self.canv.setStrokeColor(ACCENT)
        self.canv.setLineWidth(1.5)
        path = self.canv.beginPath()
        path.moveTo(*pts[0])
        for p in pts[1:]:
            path.lineTo(*p)
        path.close()
        self.canv.drawPath(path, stroke=1, fill=1)

        for px, py in pts:
            self.canv.setFillColor(ACCENT)
            self.canv.circle(px, py, 2.5, fill=1, stroke=0)

        for i, (label, _) in enumerate(self.data):
            a  = ang[i]
            lx = cx + (R + 10) * math.cos(a)
            ly = cy + (R + 10) * math.sin(a)
            self.canv.setFont("Helvetica-Bold", 6.5)
            self.canv.setFillColor(SLATE)
            self.canv.drawCentredString(lx, ly, label)

        lx = self.width * 0.70
        self.canv.setFont("Helvetica-Bold", 7.5)
        self.canv.setFillColor(ACCENT)
        self.canv.drawString(lx, cy + R * 0.5 + 8, "Score Breakdown")
        for i, (label, val) in enumerate(self.data):
            yy  = cy + R * 0.3 - i * 9
            clr = GREEN if val >= 65 else AMBER if val >= 40 else RED
            self.canv.setFillColor(clr)
            self.canv.roundRect(lx, yy, 5, 5, 1, fill=1, stroke=0)
            self.canv.setFont("Helvetica", 6.5)
            self.canv.setFillColor(SLATE)
            self.canv.drawString(lx + 8, yy + 1, f"{label}: {val:.0f}")

    def wrap(self, aw, ah):
        return self.width, self.height


class _TagChip(Flowable):
    """Row of bordered pill tags."""

    def __init__(self, tags: List[str], fg, bg, w: float = 160 * mm):
        super().__init__()
        self.tags  = tags
        self.fg    = fg
        self.bg    = bg
        self.width = w
        self.height = 14

    def draw(self):
        x = 0
        for tag in self.tags:
            tw = len(tag) * 5.2 + 18
            self.canv.setFillColor(self.bg)
            self.canv.setStrokeColor(self.fg)
            self.canv.setLineWidth(0.6)
            self.canv.roundRect(x, 1, tw, 11, 4, fill=1, stroke=1)
            self.canv.setFont("Helvetica-Bold", 7.5)
            self.canv.setFillColor(self.fg)
            self.canv.drawString(x + 9, 4, tag)
            x += tw + 7

    def wrap(self, aw, ah):
        return self.width, self.height


# ─── Layout helpers ───────────────────────────────────────────────────────────

def _info_grid(rows: List[Tuple[str, str]]) -> Table:
    data = [[_P(k, _LBL), _P(v, _VAL)] for k, v in rows]
    t = Table(data, colWidths=[52 * mm, 108 * mm])
    t.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [SLATE_L, WHITE]),
        ("BOX",            (0, 0), (-1, -1), 0.8, BORDER),
        ("GRID",           (0, 0), (-1, -1), 0.3, BORDER),
        ("TOPPADDING",     (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 4),
        ("LEFTPADDING",    (0, 0), (-1, -1), 7),
    ]))
    return t


def _notice(text: str, bg=ACCENT_L, border=ACCENT) -> Table:
    t = Table([[_P(text, _mk("nb", fontSize=8, leading=12, textColor=SLATE))]],
              colWidths=[160 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("BOX",           (0, 0), (-1, -1), 0.8, border),
        ("LINEBEFORE",    (0, 0), (0, -1),  3,   border),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
    ]))
    return t


def _section(title: str, items: list) -> list:
    heading = Table([[_P(title, _SEC_H)]], colWidths=[160 * mm])
    heading.setStyle(TableStyle([
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("LINEBELOW",     (0, 0), (-1, -1), 1.2, ACCENT),
    ]))
    return [heading, Spacer(1, 3 * mm)] + items + [Spacer(1, 5 * mm)]


def _score_color(value: float, max_val: float = 100, invert: bool = False):
    pct = value / max_val
    if invert:
        pct = 1.0 - pct
    return GREEN if pct >= 0.65 else AMBER if pct >= 0.40 else RED


# ─── Page canvas callbacks ────────────────────────────────────────────────────

def _draw_cover(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(ACCENT)
    canvas.rect(0, h - 18 * mm, w, 18 * mm, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(15 * mm, h - 11 * mm, "MindMap")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(w - 15 * mm, h - 11 * mm,
                           "Student Psychological Assessment")
    canvas.setFillColor(SLATE_L)
    canvas.rect(0, 0, w, 14 * mm, fill=1, stroke=0)
    canvas.setFont("Helvetica-Oblique", 7)
    canvas.setFillColor(SLATE_MID)
    canvas.drawCentredString(w / 2, 5 * mm,
        "Confidential · For self-reflection only · Not a clinical diagnosis")
    canvas.restoreState()


def _draw_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(1.5)
    canvas.line(15 * mm, h - 8 * mm, w - 15 * mm, h - 8 * mm)
    canvas.setFont("Helvetica-Bold", 7)
    canvas.setFillColor(ACCENT)
    canvas.drawString(15 * mm, h - 6.5 * mm, "MindMap")
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(SLATE_MID)
    canvas.drawString(34 * mm, h - 6.5 * mm,
                      "Student Psychological Assessment Report")
    canvas.drawRightString(w - 15 * mm, h - 6.5 * mm,
                           datetime.date.today().strftime("%d %B %Y"))
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(15 * mm, 10 * mm, w - 15 * mm, 10 * mm)
    canvas.setFont("Helvetica-Oblique", 6.5)
    canvas.setFillColor(SLATE_MID)
    canvas.drawString(15 * mm, 6.5 * mm,
        "Confidential · For self-reflection only · Not a clinical diagnosis")
    canvas.setFont("Helvetica-Bold", 7)
    canvas.setFillColor(ACCENT)
    canvas.drawRightString(w - 15 * mm, 6.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


# ─── Report data parser ───────────────────────────────────────────────────────

def _parse(report_text: str) -> dict:
    """
    Extract key values from the plain-text report_text produced by the app.
    Falls back to safe defaults so the PDF always renders even if parsing fails.
    """
    def _find(pattern: str, default):
        m = re.search(pattern, report_text, re.IGNORECASE)
        if m:
            try:
                return type(default)(m.group(1))
            except Exception:
                return default
        return default

    def _find_str(pattern: str, default: str = "—") -> str:
        m = re.search(pattern, report_text, re.IGNORECASE)
        return m.group(1).strip() if m else default

    name          = _find_str(r"Student:\s*(.+)")
    overall       = _find(r"Overall Psychological Health Score:\s*([\d.]+)", 0.0)
    stress_idx    = _find(r"Stress Index:\s*([\d.]+)", 50.0)
    anxiety       = _find(r"Anxiety Level:\s*([\d.]+)", 50.0)
    sleep_hrs     = _find(r"Sleep Quality:\s*([\d.]+)", 7)
    motivation    = _find(r"Motivation Score:\s*([\d.]+)", 60.0)
    confidence_raw= _find_str(r"Confidence Level:\s*([^\n]+)", "3/5")
    sgpa          = _find(r"SGPA:\s*([\d.]+)", 6.0)
    social_iso    = _find(r"Social Isolation Index:\s*([\d.]+)", 5.0)
    profile       = _find_str(r"(High stress|Moderate stress|Low stress)[^\n]*", "Moderate Stress Profile")
    learning_mode = _find_str(r"Recommended Mode:\s*([^\n]+)", "Hybrid")
    living        = _find_str(r"Living Situation:\s*([^\n]+)", "—")
    financial     = _find_str(r"Financial Situation:\s*([^\n]+)", "—")
    risk_flag     = _find_str(r"Risk Flag:\s*([^\n]+)", "—")
    atkt          = _find_str(r"ATKT Status:\s*([^\n]+)", "No")
    archetype     = _find_str(r"Archetype:\s*([^\n]+)", "—")

    # confidence fraction → percent
    conf_match = re.match(r"([\d.]+)\s*/\s*([\d.]+)", confidence_raw)
    confidence = (float(conf_match.group(1)) / float(conf_match.group(2)) * 100
                  if conf_match else 60.0)

    # strengths / growth (multi-line after their header)
    strengths = re.findall(r"Identified Strengths:\s*(.+)", report_text)
    strengths = [s.strip() for s in strengths[0].split(",")] if strengths else []

    growth_areas = re.findall(r"Areas for Growth:\s*(.+)", report_text)
    growth_areas = [s.strip() for s in growth_areas[0].split(",")] if growth_areas else []

    # 30/60/90 action plan
    plan_blocks: dict = {}
    for phase, pattern in [
        ("Days 1–30",  r"First 30 Days:(.*?)(?:Days 31|$)"),
        ("Days 31–60", r"Days 31-60:(.*?)(?:Days 61|$)"),
        ("Days 61–90", r"Days 61-90:(.*?)(?:DISCLAIMER|$)"),
    ]:
        m = re.search(pattern, report_text, re.S | re.IGNORECASE)
        if m:
            tasks = [t.strip("- \t") for t in m.group(1).strip().splitlines()
                     if t.strip().startswith("-")]
            plan_blocks[phase] = tasks

    return dict(
        name=name,
        overall=overall,
        stress_idx=stress_idx,
        anxiety=anxiety,
        sleep_hrs=int(sleep_hrs),
        motivation=motivation,
        confidence=confidence,
        sgpa=sgpa,
        social_iso=social_iso * 10,       # /10 → percent
        profile=profile,
        learning_mode=learning_mode,
        living=living,
        financial=financial,
        risk_flag=risk_flag,
        atkt=atkt,
        archetype=archetype,
        strengths=strengths,
        growth_areas=growth_areas,
        plan=plan_blocks,
        date=datetime.date.today().strftime("%d %B %Y"),
        report_id=f"MMP-{datetime.date.today().strftime('%Y')}-AUTO",
    )


# ─── Core build function ──────────────────────────────────────────────────────

def _build_story(d: dict) -> list:
    """Return a ReportLab story list from parsed data dict."""
    story = []

    # ── COVER ─────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 30 * mm))
    story.append(_P("MindMap",
                    _mk("lo", fontName="Helvetica-Bold", fontSize=36,
                        textColor=ACCENT, alignment=TA_CENTER, leading=44)))
    story.append(Spacer(1, 2 * mm))
    story.append(_P("Student Psychological Assessment Report",
                    _mk("sl", fontSize=12, textColor=SLATE_MID,
                        alignment=TA_CENTER, leading=16)))
    story.append(Spacer(1, 14 * mm))

    # name card
    nc = Table(
        [[_P(d["name"],
             _mk("nn", fontName="Helvetica-Bold", fontSize=22,
                 textColor=BLACK, alignment=TA_CENTER))],
         [_P(d.get("program", ""),
             _mk("np", fontSize=9.5, textColor=SLATE_MID, alignment=TA_CENTER))],
         [_P(f'Report ID: {d["report_id"]}  ·  {d["date"]}',
             _mk("nr", fontSize=8.5, textColor=SLATE_MID, alignment=TA_CENTER))]],
        colWidths=[130 * mm])
    nc.setStyle(TableStyle([
        ("BOX",           (0, 0), (-1, -1), 1.2, ACCENT),
        ("LINEABOVE",     (0, 0), (-1,  0), 4,   ACCENT),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("BACKGROUND",    (0, 0), (-1, -1), WHITE),
    ]))
    story.append(nc)
    story.append(Spacer(1, 10 * mm))

    # cover score pills
    def _pill(label, val, clr):
        t = Table([[_P(f"<b>{val}</b>",
                       _mk("cp", fontSize=14, textColor=clr, alignment=TA_CENTER)),
                    _P(label,
                       _mk("cl", fontSize=8, textColor=SLATE_MID,
                           alignment=TA_CENTER))]],
                  colWidths=[35 * mm, 35 * mm])
        t.setStyle(TableStyle([
            ("BOX",           (0, 0), (-1, -1), 0.8, BORDER),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW",     (0, 0), (-1,  0), 2, clr),
        ]))
        return t

    risk_clr = GREEN if "LOW" in d["risk_flag"].upper() else AMBER
    pills = Table([[
        _pill("Overall Score",  f'{d["overall"]:.1f}/100', AMBER),
        _pill("Academic SGPA",  f'{d["sgpa"]:.1f}/10',     GREEN),
        _pill("Risk Level",     d["risk_flag"],             risk_clr),
    ]], colWidths=[70 * mm] * 3)
    pills.setStyle(TableStyle([
        ("LEFTPADDING",  (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
    ]))
    story.append(pills)
    story.append(PageBreak())

    # ── SECTION 1: Student Information ────────────────────────────────────────
    story.extend(_section("1.  Student Information", [
        _info_grid([
            ("Full Name",         d["name"]),
            ("Program",           d.get("program", "—")),
            ("Living Situation",   d["living"]),
            ("Financial Status",   d["financial"]),
            ("Academic Risk",      d["risk_flag"]),
            ("SGPA / ATKT",       f'{d["sgpa"]} / {d["atkt"]}'),
            ("Recommended Mode",  d["learning_mode"]),
            ("Report ID",         d["report_id"]),
        ])
    ]))

    # ── SECTION 2: Score Overview (mini cards) ────────────────────────────────
    cards = Table([[
        _ScoreCard("Overall Health",
                   f'{d["overall"]:.0f}/100',
                   _score_color(d["overall"]), 38 * mm, 22 * mm),
        _ScoreCard("Motivation",
                   f'{d["motivation"]:.0f}/100',
                   _score_color(d["motivation"]), 38 * mm, 22 * mm),
        _ScoreCard("Anxiety",
                   f'{d["anxiety"]:.0f}/100',
                   _score_color(d["anxiety"], invert=True), 38 * mm, 22 * mm),
        _ScoreCard("Stress Index",
                   f'{d["stress_idx"]:.0f}%',
                   _score_color(d["stress_idx"], invert=True), 38 * mm, 22 * mm),
    ]], colWidths=[41 * mm] * 4)
    cards.setStyle(TableStyle([
        ("LEFTPADDING",  (0, 0), (-1, -1), 1),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING",   (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 0),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.extend(_section("2.  Score Overview", [cards, Spacer(1, 2 * mm)]))

    # ── SECTION 3: Bar Chart ──────────────────────────────────────────────────
    resilience = round((d["motivation"] + d["confidence"]) / 2)
    bar_data = [
        ("Motivation",      d["motivation"],       100, GREEN),
        ("Confidence",      d["confidence"],       100, GREEN),
        ("Academic (SGPA)", d["sgpa"] * 10,        100, GREEN),
        ("Overall Health",  d["overall"],          100, AMBER),
        ("Resilience",      resilience,            100, AMBER),
        ("Sleep Score",     d["sleep_hrs"] * 10,   100, AMBER),
        ("Social Isolation",d["social_iso"],       100, AMBER),
        ("Stress Index",    d["stress_idx"],       100, RED),
        ("Anxiety Level",   d["anxiety"],          100, RED),
    ]
    story.extend(_section("3.  Psychological Profile — Bar Chart",
                          [_HBarChart(bar_data, w=160 * mm, row_h=16)]))

    # ── SECTION 4: Radar Chart ────────────────────────────────────────────────
    radar_data = [
        ("Motivation",  d["motivation"]),
        ("Confidence",  d["confidence"]),
        ("Resilience",  resilience),
        ("Academic",    d["sgpa"] * 10),
        ("Social",      100 - d["social_iso"]),
        ("Wellbeing",   d["overall"]),
    ]
    story.extend(_section("4.  Competency Radar",
                          [_RadarChart(radar_data)]))

    # ── SECTION 5: Pie Charts ─────────────────────────────────────────────────
    pie1 = _PieChart(
        [("Stress",      d["stress_idx"]),
         ("No Stress",   100 - d["stress_idx"])],
        title="Stress", radius=24 * mm, w=80 * mm, h=64 * mm)

    pie2 = _PieChart(
        [("Anxiety",  d["anxiety"]),
         ("Calm",     100 - d["anxiety"])],
        title="Anxiety", radius=24 * mm, w=80 * mm, h=64 * mm)

    row2 = Table([[pie1, pie2]], colWidths=[82 * mm, 82 * mm])
    row2.setStyle(TableStyle([
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING",   (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 0),
    ]))

    pie3 = _PieChart(
        [("Motivation",  d["motivation"]),
         ("Confidence",  d["confidence"]),
         ("Resilience",  resilience),
         ("Sleep Score", d["sleep_hrs"] * 10),
         ("Academic",    d["sgpa"] * 10)],
        title="Profile", radius=27 * mm, w=160 * mm, h=72 * mm)

    story.extend(_section("5.  Wellness Distribution — Pie Charts",
                          [row2, Spacer(1, 3 * mm), pie3]))

    # ── SECTION 6: Archetype & Strengths ──────────────────────────────────────
    arch_desc = d.get("archetype_desc", "")
    arch_box = Table(
        [[_P(f'"{d["archetype"]}"',
             _mk("ab", fontName="Helvetica-Bold", fontSize=13,
                 textColor=ACCENT, alignment=TA_CENTER)),
          _P(arch_desc,
             _mk("ad", fontSize=8.5, textColor=SLATE,
                 alignment=TA_CENTER, leading=13))]],
        colWidths=[60 * mm, 100 * mm])
    arch_box.setStyle(TableStyle([
        ("BOX",           (0, 0), (-1, -1), 0.8, ACCENT),
        ("LINEBEFORE",    (0, 0), (0,  -1), 3,   ACCENT),
        ("BACKGROUND",    (0, 0), (-1, -1), ACCENT_L),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    arch_items = [arch_box]
    if d["strengths"]:
        arch_items += [Spacer(1, 4 * mm),
                       _P("Identified Strengths", _SUB_H),
                       _TagChip(d["strengths"], GREEN, GREEN_L)]
    if d["growth_areas"]:
        arch_items += [Spacer(1, 4 * mm),
                       _P("Areas for Growth", _SUB_H),
                       _TagChip(d["growth_areas"], AMBER, AMBER_L)]

    story.extend(_section("6.  Student Archetype & Strengths", arch_items))

    # ── SECTION 7: 30/60/90 Action Plan ──────────────────────────────────────
    if d["plan"]:
        plan_rows = []
        colors_map = {"Days 1–30": GREEN, "Days 31–60": AMBER, "Days 61–90": ACCENT}
        for phase, tasks in d["plan"].items():
            clr = colors_map.get(phase, SLATE_MID)
            task_text = "<br/>".join(f"• {t}" for t in tasks)
            plan_rows.append([
                _P(phase, _mk("ph", fontName="Helvetica-Bold", fontSize=9,
                               textColor=clr, alignment=TA_CENTER)),
                _P(task_text, _mk("pt", fontSize=8, leading=13, textColor=SLATE)),
            ])
        plan = Table(plan_rows, colWidths=[28 * mm, 132 * mm])
        plan.setStyle(TableStyle([
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [SLATE_L, WHITE]),
            ("BOX",            (0, 0), (-1, -1), 0.8, BORDER),
            ("GRID",           (0, 0), (-1, -1), 0.3, BORDER),
            ("TOPPADDING",     (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING",  (0, 0), (-1, -1), 8),
            ("LEFTPADDING",    (0, 0), (-1, -1), 8),
            ("RIGHTPADDING",   (0, 0), (-1, -1), 8),
            ("VALIGN",         (0, 0), (-1, -1), "TOP"),
            ("ALIGN",          (0, 0), (0,  -1), "CENTER"),
            ("VALIGN",         (0, 0), (0,  -1), "MIDDLE"),
        ]))
        story.extend(_section("7.  30 / 60 / 90 Day Action Plan",
                              [plan]))

    # ── Disclaimer ────────────────────────────────────────────────────────────
    story.append(_rule(BORDER, 0.5))
    story.append(Spacer(1, 3 * mm))
    story.append(_notice(
        "<b>Disclaimer:</b> This report is generated by an AI-powered assessment "
        "tool and is intended for self-reflection and educational guidance only. "
        "It does not constitute a clinical diagnosis. Please consult a qualified "
        "mental health professional for personalised clinical assessment.",
        bg=SLATE_L, border=SLATE_MID))

    return story


# ─── Public API ───────────────────────────────────────────────────────────────

def generate_pdf(report_text: str,
                 filename: str = "/tmp/student_report.pdf",
                 student_meta: dict | None = None) -> str:
    """
    Generate a professional MindMap assessment PDF.

    Parameters
    ----------
    report_text : str
        The raw plain-text report string produced by your assessment engine.
        Key fields are parsed automatically (name, scores, action plan, etc.).
    filename : str
        Output file path.  Defaults to "/tmp/student_report.pdf".
    student_meta : dict, optional
        Extra fields that override auto-parsed values.  Supported keys:
            name, program, overall, stress_idx, anxiety, sleep_hrs,
            motivation, confidence, sgpa, social_iso, profile,
            learning_mode, living, financial, risk_flag, atkt,
            archetype, archetype_desc, strengths (list), growth_areas (list),
            plan (dict: {"Days 1–30": [...], ...}), report_id

    Returns
    -------
    str
        Absolute path to the generated PDF file.
    """
    data = _parse(report_text)
    if student_meta:
        data.update(student_meta)

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"MindMap Assessment — {data['name']}",
        author="MindMap Assessment System",
    )

    story = _build_story(data)

    def _on_page(canvas, doc):
        if doc.page == 1:
            _draw_cover(canvas, doc)
        else:
            _draw_page(canvas, doc)

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    return filename