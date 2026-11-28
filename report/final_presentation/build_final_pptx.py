#!/usr/bin/env python3
"""Build the final B.Tech project presentation in the COEP navy-sidebar format.

Format reference: "B.Tech Midsem Presentation(Final).pdf" in this folder.
16:9, navy left sidebar (university, group ID, eight section names with the current one
in white), navy Cambria titles, Calibri body, small grey footer with the page number.
All numbers come from report/final_report/coeptech_cse_report_substitute.tex;
all diagrams come from the report figures.

Run:  .venv/bin/python report/final_presentation/build_final_pptx.py
"""
import os
import re

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
OUT = os.path.join(HERE, "UWB_RTLS_Final_Presentation.pptx")

GROUP_ID = "UGProject_TY_CSE43"
UNIV = "COEP Technological University, Pune"
DATE = "November 2026"
TITLE = "UWB Real-Time Locating System with Learned NLOS Bias Correction"
GUIDE = "Dr. H. D. Gadade"
STUDENTS = [("Nahush Kale", "612203081"), ("Akshad Lohiya", "612303104"),
            ("Purnank Vasaikar", "612303193")]

# sidebar sections exactly as in the format, with their y position (inches)
SECTIONS = ["Introduction", "Literature Review", "Problem Statement", "Objectives",
            "Proposed Methodology", "Results & Discussion", "Conclusion & Future Scope",
            "References"]
NAV_Y = [1.651, 1.951, 2.251, 2.532, 2.814, 3.114, 3.414, 3.714]


def img(name):
    return os.path.join(IMG, name)


# --- palette (format) ---------------------------------------------------------------
NAVY = RGBColor(0x16, 0x30, 0x4F)
NAV_OFF = RGBColor(0x8F, 0xA6, 0xC0)
TEXT = RGBColor(0x1A, 0x1A, 0x1A)
SLATE = RGBColor(0x4A, 0x5A, 0x6A)
FOOT = RGBColor(0x72, 0x72, 0x72)
ROW_ALT = RGBColor(0xEE, 0xF1, 0xF5)
BORDER = RGBColor(0xC7, 0xD0, 0xDA)
CAP_BLUE = RGBColor(0x2E, 0x5C, 0x9A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x1B, 0x6E, 0x34)
RED = RGBColor(0xA0, 0x1E, 0x1E)
PRED_BG = RGBColor(0xFB, 0xEC, 0xEC)

SERIF, SANS = "Cambria", "Calibri"

prs = Presentation()
prs.slide_width = Inches(10)
prs.slide_height = Inches(5.625)
BLANK = prs.slide_layouts[6]

# content area to the right of the sidebar
X0, X1, Y0, Y1 = 1.92, 9.62, 1.0, 5.15
W = X1 - X0
BODY = 13.5

_state = {"n": 0, "fig": 0, "tab": 0}
_page_boxes = []


def I(x):
    return Inches(x)


# --- text helpers ----------------------------------------------------------------
_TOKEN = re.compile(r"(\*\*.+?\*\*|_\{.+?\}|\^\{.+?\})")


def rich(p, text, size=BODY, color=TEXT, bold=False, italic=False, font=SANS):
    """Add runs to paragraph p. Markup: **bold**, _{subscript}, ^{superscript}."""
    for tok in _TOKEN.split(text):
        if not tok:
            continue
        b, base, t = bold, None, tok
        if tok.startswith("**"):
            t, b = tok[2:-2], True
        elif tok.startswith("_{"):
            t, base = tok[2:-1], "-25000"
        elif tok.startswith("^{"):
            t, base = tok[2:-1], "30000"
        r = p.add_run()
        r.text = t
        f = r.font
        f.size, f.bold, f.italic, f.name = Pt(size), b, italic, font
        f.color.rgb = color
        if base:
            r.font._rPr.set("baseline", base)
    return p


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP, margin=0.02):
    tb = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = I(margin)
    tf.margin_top = tf.margin_bottom = I(0.01)
    tf.vertical_anchor = anchor
    return tf


def para(tf, first):
    return tf.paragraphs[0] if first else tf.add_paragraph()


def text(slide, x, y, w, h, lines, size=BODY, color=TEXT, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, bold=False, italic=False, space=3, font=SANS):
    tf = textbox(slide, x, y, w, h, anchor)
    if isinstance(lines, str):
        lines = [lines]
    for i, ln in enumerate(lines):
        p = para(tf, i == 0)
        p.alignment = align
        p.space_after = Pt(space)
        rich(p, ln, size, color, bold, italic, font)
    return tf


def _indent(p, mar, ind):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(I(mar))))
    pPr.set("indent", str(-int(I(ind))))
    return pPr


def _bullet(p, char, mar, ind):
    pPr = _indent(p, mar, ind)
    etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Arial")
    etree.SubElement(pPr, qn("a:buChar")).set("char", char)


def _numbered(p, mar, ind):
    pPr = _indent(p, mar, ind)
    etree.SubElement(pPr, qn("a:buFont")).set("typeface", SANS)
    etree.SubElement(pPr, qn("a:buAutoNum")).set("type", "arabicPeriod")


def bullets(slide, x, y, w, h, items, size=BODY, space=8, numbered=False, tf=None):
    """items: str, or (str, level). Format bullet: '•' with text indented 0.375 in."""
    first = tf is None
    if tf is None:
        tf = textbox(slide, x, y, w, h)
    for it in items:
        t, lvl = (it, 0) if isinstance(it, str) else it
        p = para(tf, first)
        first = False
        p.space_after = Pt(space)
        if numbered:
            _numbered(p, 0.42, 0.42)
        elif lvl == 0:
            _bullet(p, "•", 0.375, 0.375)
        else:
            _bullet(p, "•", 0.6, 0.2)
        rich(p, t, size if lvl == 0 else size - 1)
    return tf


def heading(tf, msg, size=14, first=False, space_before=6):
    """Bold run-in heading inside a text frame, like 'Primary objectives:' in the format."""
    p = para(tf, first)
    p.space_before = Pt(0 if first else space_before)
    p.space_after = Pt(4)
    rich(p, f"**{msg}**", size)


def sections(slide, x, y, w, h, blocks, size=12.5, hsize=13.5, space=4):
    """blocks: [(heading, [bullets])] stacked in one frame."""
    tf = textbox(slide, x, y, w, h)
    for k, (head, items) in enumerate(blocks):
        heading(tf, head, hsize, first=(k == 0))
        bullets(slide, 0, 0, 0, 0, items, size=size, space=space, tf=tf)
    return tf


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, lw=1.0):
    sp = slide.shapes.add_shape(shape, I(x), I(y), I(w), I(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(lw)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = 0.12
    sp.shadow.inherit = False
    return sp


def picture(slide, path, x, y, w, h):
    """Fit image inside the box keeping aspect ratio; returns placed bounds."""
    from PIL import Image
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    slide.shapes.add_picture(path, I(px), I(py), I(pw), I(ph))
    return px, py, pw, ph


def figure(slide, path, x, y, w, h, caption, cap_size=10):
    """Picture with a blue 'Figure n:' caption underneath, as in the format."""
    px, py, pw, ph = picture(slide, path, x, y, w, h - 0.28)
    _state["fig"] += 1
    text(slide, x, py + ph + 0.04, w, 0.3, f"Figure {_state['fig']}: {caption}",
         size=cap_size, color=CAP_BLUE, align=PP_ALIGN.CENTER)
    return px, py, pw, ph


def caption(slide, x, y, w, msg):
    """Italic 'Table n:' caption above a table."""
    _state["tab"] += 1
    text(slide, x, y, w, 0.28, f"Table {_state['tab']}: {msg}", size=10, color=SLATE,
         italic=True)


def stat(slide, x, y, w, h, big, note):
    """Format's stat card: navy border, large serif number, small centred note."""
    rect(slide, x, y, w, h, WHITE, line=NAVY, lw=1.25)
    tf = textbox(slide, x + 0.06, y + 0.06, w - 0.12, h - 0.1, anchor=MSO_ANCHOR.MIDDLE)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    rich(p, f"**{big}**", 20, NAVY, font=SERIF)
    p = tf.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    rich(p, note, 9, SLATE)


def pill_rows(slide, rows, y=Y0 + 0.05, gap=0.56, size=13):
    """Format's methodology rows: navy rounded label + description."""
    for k, (label, desc) in enumerate(rows):
        yy = y + k * gap
        rect(slide, X0, yy, 1.15, 0.36, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        text(slide, X0, yy, 1.15, 0.36, f"**{label}**", size=12, color=WHITE,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, font=SERIF)
        text(slide, X0 + 1.35, yy - 0.04, W - 1.35, 0.5, desc, size=size,
             anchor=MSO_ANCHOR.MIDDLE)


def badge(slide, x, y, w, msg):
    rect(slide, x, y, w, 0.3, PRED_BG, line=RED, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(slide, x, y, w, 0.3, f"**{msg}**", size=11, color=RED, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)


def _cell_border(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        ln = etree.SubElement(tcPr, qn(tag))
        ln.set("w", str(int(Pt(0.75))))
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr")).set("val", str(BORDER))


def table(slide, x, y, w, rows, col_w, size=11, row_h=0.3, head_h=None, bold_rows=(),
          align=None, section_rows=()):
    """Navy header with white text, alternating pale rows (format's table style)."""
    nr, nc = len(rows), len(rows[0])
    shp = slide.shapes.add_table(nr, nc, I(x), I(y), I(w), I(row_h * nr))
    tbl = shp.table
    tblPr = shp._element.graphic.graphicData.tbl.tblPr
    for attr in ("firstRow", "bandRow"):
        tblPr.set(attr, "0")
    tot = sum(col_w)
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = I(w * cw / tot)
    for i in range(nr):
        tbl.rows[i].height = I(head_h if (i == 0 and head_h) else row_h)
        if i in section_rows:
            tbl.cell(i, 0).merge(tbl.cell(i, nc - 1))
        for j in range(nc):
            c = tbl.cell(i, j)
            if c.is_spanned:
                continue
            c.margin_left = c.margin_right = I(0.06)
            c.margin_top = c.margin_bottom = I(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY if i == 0 else (ROW_ALT if i % 2 == 0 else WHITE)
            _cell_border(c)
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            if align and i not in section_rows:
                p.alignment = align[j]
            elif j > 0 and i not in section_rows:
                p.alignment = PP_ALIGN.CENTER
            rich(p, rows[i][j], size, WHITE if i == 0 else TEXT,
                 bold=(i == 0 or i in bold_rows), italic=(i in section_rows))
    return shp


# --- slide chrome -------------------------------------------------------------------
def chrome(slide, active=None, title=None, nav=True):
    rect(slide, 0, 0, 1.62, 5.625, NAVY)
    text(slide, 0.12, 0.19, 1.15, 0.75, UNIV, size=10.5, color=WHITE, bold=True, font=SERIF,
         space=0)
    text(slide, 0.12, 1.0, 1.45, 0.3, ["Group ID:", GROUP_ID], size=9, color=WHITE, space=0)
    if nav:
        for name, y in zip(SECTIONS, NAV_Y):
            on = name == active
            text(slide, 0.12, y, 1.5, 0.22, name, size=8.5,
                 color=WHITE if on else NAV_OFF, bold=on)
    if title:
        text(slide, X0, 0.36, W, 0.5, title, size=26, color=NAVY, bold=True, font=SERIF)
    text(slide, X0, 5.3, 5.5, 0.2, f"Group ID: {GROUP_ID}    {UNIV}", size=8, color=FOOT)
    _state["n"] += 1
    tf = textbox(slide, 9.1, 5.3, 0.55, 0.2)
    tf.paragraphs[0].alignment = PP_ALIGN.RIGHT
    _page_boxes.append(tf)


def new(title, section):
    s = prs.slides.add_slide(BLANK)
    chrome(s, section, title)
    return s


L_ = [PP_ALIGN.LEFT]
C_ = [PP_ALIGN.CENTER]

# =====================================================================================
# Title
# =====================================================================================
s = prs.slides.add_slide(BLANK)
chrome(s, nav=False)
text(s, X0, 0.58, W, 0.55, ["Final B. Tech.", "Presentation on"], size=15, color=SLATE,
     font=SERIF, space=0)
text(s, X0, 1.25, W, 0.9, TITLE, size=24, color=NAVY, bold=True, font=SERIF)
text(s, X0, 2.62, 3.8, 0.25, "**Presented by**", size=13)
text(s, X0, 2.88, 3.8, 0.85, [f"{n}, MIS: {m}" for n, m in STUDENTS], size=13, space=3)
text(s, 5.82, 2.62, 3.0, 0.25, "**Project Guide**", size=13)
text(s, 5.82, 2.9, 3.0, 0.25, GUIDE, size=13)
text(s, X0, 4.12, W, 0.8, ["Department of Computer Science & Engineering", UNIV, DATE],
     size=12.5, color=NAVY, font=SERIF, space=2)

# =====================================================================================
# Contents
# =====================================================================================
s = prs.slides.add_slide(BLANK)
chrome(s, nav=False, title="Contents")
bullets(s, X0, Y0 - 0.1, 5.0, 4.0, SECTIONS, size=14, space=7, numbered=True)

# =====================================================================================
# Introduction
# =====================================================================================
s = new("Introduction", "Introduction")
bullets(s, X0, Y0 - 0.02, W, 2.9, [
    "A Real-Time Locating System (RTLS) continuously tracks goods, tools, vehicles and staff "
    "in warehouses, factories and hospitals.",
    "GPS fails indoors; Wi-Fi and BLE signal strength reach only about 1 m: the right room, "
    "not the right shelf.",
    "Ultra-wideband (UWB) times nanosecond pulses, so distance can be measured to a few "
    "centimetres; the low-cost DW1000 radio makes this affordable.",
    "An obstacle on the direct path makes the distance too long (NLOS error), the largest "
    "error source in low-cost systems.",
    "Our project: ESP32 + DW1000 nodes and a Raspberry Pi that learn and subtract this error, "
    "shown on a live 3D digital twin.",
], size=13, space=6)
cw = (W - 0.3) / 3
for k, (big, note) in enumerate([
        ("≈ 1 m", "Wi-Fi / BLE signal-strength error: room level only [1]"),
        ("Few cm", "UWB time-of-flight ranging on a clear path [3]"),
        ("Always +", "NLOS error lengthens distances and does not average out [8]")]):
    stat(s, X0 + k * (cw + 0.15), 4.05, cw, 0.95, big, note)

s = new("Ranging, NLOS Error and the Power Gap", "Introduction")
tf = textbox(s, X0, Y0 - 0.05, 3.7, 0.3)
heading(tf, "DS-TWR ranging:", 13.5, first=True)
picture(s, img("dstwr.png"), X0, Y0 + 0.3, 3.7, 1.85)
bullets(s, X0, 3.25, 3.75, 1.9, [
    "Poll → Response → Final",
    "Each radio uses only its own clock: no anchor synchronisation [5]",
    "d̂ = c · T̂_{prop}",
], size=12.5, space=4)
sections(s, 5.85, Y0 - 0.05, 3.8, 4.15, [
    ("Ranging error model:", [
        "d̂ = d + b + n + β",
        "b: antenna delay → calibrate once",
        "n: zero-mean noise → Kalman filter",
        "β ≥ 0: NLOS excess length; persistent, so filters cannot remove it [8]",
    ]),
    ("DW1000 power gap:", [
        "ΔP = P_{RX} − P_{FP} (total minus first-path power) [7]",
        "Small on a clear path; widens when an obstacle weakens the first path",
        "Free with every frame; no CIR download",
    ]),
], size=12.5, hsize=13.5)

# =====================================================================================
# Literature Review
# =====================================================================================
s = new("Literature Review", "Literature Review")
tf = textbox(s, X0, Y0 - 0.05, W, 4.2)
lit = [
    ("1. Indoor positioning surveys", "UWB is the most accurate indoor radio; DW1000 designs "
     "dominate low-cost prototypes [1, 2]."),
    ("2. UWB ranging and its errors", "Multipath limits [3, 4]; asymmetric DS-TWR [5]; DW1000 "
     "error sources such as antenna delay and NLOS [6]."),
    ("3. NLOS from the CIR with deep learning", "CNNs on the channel impulse response [11, 12]; "
     "the best results need the full CIR [13]."),
    ("4. NLOS from chip diagnostics", "First-path power classes [10]; WLS + Kalman filter [15]; "
     "XGBoost LOS/NLOS classifier [14]."),
    ("5. Low-cost systems and data", "TDoA RTLS [16]; ESP32 + DWM3000 [17]; UTIL dataset with "
     "real DW1000 links and Vicon truth [18]."),
    ("6. Digital twins", "A virtual model kept in step with the physical system [22]."),
]
for k, (head, body) in enumerate(lit):
    heading(tf, head, 12.5, first=(k == 0), space_before=4)
    p = tf.add_paragraph()
    p.space_after = Pt(2)
    _bullet(p, "•", 0.5, 0.2)
    rich(p, body, 12)

s = new("Literature Review: Comparison", "Literature Review")
caption(s, X0, Y0 - 0.08, W, "Closest UWB systems, from the cited descriptions")
table(s, X0, Y0 + 0.22, W, [
    ["System", "Hardware", "Ranging", "NLOS handling"],
    ["Kolakowski & Modelski [10]", "UWB", "TOA", "First-path power classes, class bias, EKF"],
    ["Fan & Du [15]", "DW1000", "DS-TWR", "Weighted least squares + Kalman filter"],
    ["Bregar & Mohorčič [11]", "UWB (CIR)", "TWR", "CNN on the raw CIR"],
    ["Yao et al. [14]", "UWB", "DS-TWR", "XGBoost LOS/NLOS classifier + Kalman filter"],
    ["Krebs & Herter [17]", "ESP32 + DWM3000", "TWR", "EKF on the tag"],
    ["Bottigliero et al. [16]", "Custom low-cost", "TDoA", "Not the main focus"],
    ["Our system", "ESP32 + DW1000", "DS-TWR", "Learned bias regression + WLS + Kalman"],
], col_w=[2.2, 1.5, 0.8, 3.2], size=10.5, row_h=0.28, bold_rows=(7,),
    align=L_ + C_ + C_ + L_)
bullets(s, X0, 3.95, W, 1.2, [
    "NLOS bias is positive and persistent, so filtering cannot remove it [8]; estimating the "
    "error helps more than only classifying the link [9].",
    "Closest hardware: Krebs & Herter [17]. Closest idea: Kolakowski [10], who uses first-path "
    "power, but as discrete classes.",
], size=12.5, space=5)

s = new("Research Gap", "Literature Review")
tf = textbox(s, X0, Y0 - 0.05, W, 4.2)
heading(tf, "Current limitations:", 14, first=True)
bullets(s, 0, 0, 0, 0, [
    "Chip-diagnostic methods label or down-weight a blocked link, but never estimate how long "
    "the error is [10, 15].",
    "Learned NLOS methods need the full CIR, which is slow to read on a cheap node [11, 12].",
    "Learned classifiers report link accuracy, not the resulting position error [14].",
    "Low-cost systems show simulation and hardware results from separate software [16, 17].",
], size=13, space=6, tf=tf)
heading(tf, "No system we found combines all three:", 14)
bullets(s, 0, 0, 0, 0, [
    "A continuous NLOS-bias estimate from a value the DW1000 reports for free",
    "Leakage-free evaluation on real DW1000 data the model has never seen",
    "One pipeline that runs unchanged on a simulator and on hardware, with a live twin",
], size=13, space=3, numbered=True, tf=tf)

# =====================================================================================
# Problem Statement
# =====================================================================================
s = new("Problem Statement", "Problem Statement")
tf = textbox(s, X0, Y0 - 0.05, W, 4.2)
heading(tf, "Core problem:", 14, first=True)
bullets(s, 0, 0, 0, 0, [
    "Build a low-cost UWB RTLS that tracks tags to centimetre–decimetre accuracy with "
    "DW1000 radios and a Raspberry Pi, removes each distance's NLOS bias using only values the "
    "radio reports, and shows live positions on a 3D digital twin, with one pipeline for "
    "simulated and real data.",
], size=13, space=4, tf=tf)
heading(tf, "Why it matters:", 14)
bullets(s, 0, 0, 0, 0, [
    "Racks, machines and goods block radio paths constantly in a warehouse.",
    "With few anchors, a down-weighted bad distance still pulls the position fix.",
    "CIR-based fixes are too heavy for cheap nodes; the power gap is free.",
    "Testing on a simulator before the radios exist saves time and bugs.",
], size=13, space=3, tf=tf)
heading(tf, "Scope:", 14)
bullets(s, 0, 0, 0, 0, [
    "Single floor, 2D at an assumed tag height; 3 anchors + 1 tag; DS-TWR (TDoA only for "
    "comparison); power gap only, no CIR.",
], size=13, space=3, tf=tf)

# =====================================================================================
# Objectives
# =====================================================================================
s = new("Objectives", "Objectives")
tf = textbox(s, X0, Y0 - 0.05, W, 4.2)
heading(tf, "Primary objectives:", 14, first=True)
bullets(s, 0, 0, 0, 0, [
    "Build ESP32 + DW1000 anchor and tag nodes that measure distance by DS-TWR.",
    "Develop a location engine on a Raspberry Pi 4: weighted multilateration and Kalman "
    "filtering.",
    "Train an ML model that predicts each distance's NLOS bias from the DW1000 power gap, "
    "evaluated leakage-free on real DW1000 data.",
    "Develop a calibrated simulator that emits the same messages as the hardware.",
    "Provide a browser 3D digital twin with zones, alerts, short-term prediction and a map "
    "editor.",
    "Keep the total hardware cost under INR 30,000.",
], size=13, space=7, numbered=True, tf=tf)

# =====================================================================================
# Proposed Methodology (requirements first; the format's sidebar has no SRS item)
# =====================================================================================
s = new("SRS: Functional Requirements", "Proposed Methodology")
caption(s, X0, Y0 - 0.08, W, "Functional requirements")
table(s, X0, Y0 + 0.22, W, [
    ["ID", "Requirement"],
    ["FR1", "Measure tag–anchor distance by DS-TWR; report P_{RX} and P_{FP} with each"],
    ["FR2", "Send each measurement from the tag to the server over Wi-Fi; anchors need power only"],
    ["FR3", "Group per-anchor messages into a cycle; compute a 2D fix from ≥ 3 anchors"],
    ["FR4", "Estimate and remove each distance's NLOS bias; fall back to rule weighting if the "
     "model is missing"],
    ["FR5", "Smooth positions over time; estimate velocity and uncertainty"],
    ["FR6", "Alert when a tag enters a forbidden zone or stops reporting"],
    ["FR7", "Show tags, anchors, walls, zones and link state live in 3D; create and edit site maps"],
    ["FR8", "Store position history for queries and analytics"],
    ["FR9", "Accept simulated readings in the same format as hardware readings"],
], col_w=[0.6, 7.1], size=11.5, row_h=0.36, align=C_ + L_)

s = new("SRS: Non-Functional Requirements", "Proposed Methodology")
caption(s, X0, Y0 - 0.08, W, "Non-functional requirements")
table(s, X0, Y0 + 0.22, W, [
    ["Type", "Requirement"],
    ["Accuracy", "Centimetre–decimetre 2D accuracy on clear paths; bounded loss with one "
     "blocked path"],
    ["Latency", "Process a cycle in much less than the 200 ms period of a 5 Hz tag"],
    ["Cost", "Total hardware under INR 30,000 (achieved: INR 28,820)"],
    ["Robustness", "Services start at boot and restart on crash; a missing model or bad packet "
     "never stops the engine"],
    ["Portability", "Same Python engine on a laptop and on the Raspberry Pi"],
    ["Maintainability", "Separate solver, data sources and UI with a versioned message format; "
     "automated tests"],
], col_w=[1.5, 6.2], size=12, row_h=0.48, align=L_ + L_)

s = new("Proposed Methodology", "Proposed Methodology")
pill_rows(s, [
    ("Range", "Tag runs DS-TWR with each anchor; sends distance, P_{RX} and P_{FP} over Wi-Fi"),
    ("Correct", "Learned model predicts each distance's NLOS bias from ΔP; engine "
     "subtracts and weights it"),
    ("Solve", "Weighted least squares (Levenberg–Marquardt) gives a 2D fix"),
    ("Smooth", "Constant-velocity Kalman filter: position, velocity, uncertainty"),
    ("Show", "Hub streams to the 3D twin with zones, alerts and a 1 s prediction"),
    ("Learn", "Offline: model trained and simulator tuned on real DW1000 data (UTIL)"),
], gap=0.66)

s = new("Three-Phase Methodology", "Proposed Methodology")
figure(s, img("methodology_I_II.png"), X0, Y0 - 0.1, W, 3.95,
       "Phase I learns offline from real DW1000 data; Phase II runs online every 200 ms.")
text(s, X0, 4.85, W, 0.3, "Phase III (evaluation): tests E-A to E-D and E1–E5, on the "
     "Experimental Setup slide.", size=11.5, align=PP_ALIGN.CENTER)

s = new("Architectural Model", "Proposed Methodology")
figure(s, img("architecture.png"), X0 - 0.05, Y0 - 0.1, 4.75, 4.3, "System architecture")
bullets(s, 6.85, Y0 + 0.1, 2.8, 4.0, [
    "Anchors only answer ranging; they need power, not a network.",
    "The tag sends each distance with P_{RX} and P_{FP} as JSON over UDP on Wi-Fi.",
    "On the Pi: cycle assembler → location engine → Socket.IO hub → browser twin.",
    "Rule: code after the data source never knows whether data is simulated or real.",
], size=12, space=7)

s = new("Processing of One Ranging Cycle", "Proposed Methodology")
figure(s, img("cycle_flow.png"), X0 - 0.05, Y0 - 0.1, 5.0, 4.3,
       "One ranging cycle from radio to twin")
bullets(s, 7.1, Y0 + 0.1, 2.55, 4.0, [
    "Released when all anchors report, or ≥ 3 within 160 ms (80% of 200 ms).",
    "Short cycles are dropped, never merged.",
    "Every source emits one versioned message: uwb.reading/1.",
    "Reply: location_update with position, velocity, zone, per-anchor bias, alerts.",
], size=11.5, space=7)

s = new("Learned NLOS Bias Model", "Proposed Methodology")
sections(s, X0, Y0 - 0.05, 3.75, 4.2, [
    ("Training data:", [
        "298,179 real DW1000 link samples, 61 UTIL recordings [18]",
        "Clear path + 6 obstacle materials, Vicon truth",
        "Label: excess length β of each link",
    ]),
    ("Model:", [
        "Histogram gradient-boosted trees [19]",
        "Predicts β in cm, not a LOS/NLOS label",
        "Single input: the power gap ΔP",
    ]),
], size=12, hsize=13.5, space=3)
sections(s, 5.85, Y0 - 0.05, 3.8, 4.2, [
    ("Honest evaluation:", [
        "Distance removed as input: every UTIL NLOS link is 3.94 m, so it 'cheats' to "
        "≈ 97% (target leakage) [20]",
        "Cross-validation folds split by recording [21]",
    ]),
    ("Applied every cycle:", [
        "b̂ = f(ΔP + δ), δ = 13.09 dB − ΔP_{0}",
        "Range ← max(0, d̂ − b̂)",
        "w = max(0.1, 1 / (1 + (b̂ / 10 cm)^{2}))",
        "Model missing → rule-based weighting",
    ]),
], size=12, hsize=13.5, space=3)

s = new("Hardware and Software Stack", "Proposed Methodology")
caption(s, X0, Y0 - 0.08, W, "Components (total hardware cost INR 28,820)")
table(s, X0, Y0 + 0.22, W, [
    ["Layer", "Technology", "Role"],
    ["Radio nodes", "ESP32-WROOM-32 + Ai-Thinker BU01 (DW1000)", "3 anchors + 1 tag"],
    ["Server", "Raspberry Pi 4", "Gateway, engine, hub"],
    ["Node firmware", "Arduino ESP32, arduino-dw1000", "DS-TWR, power readout, UDP"],
    ["Engine", "Python, NumPy, SciPy", "Cycle assembly, WLS, Kalman filter"],
    ["NLOS model", "scikit-learn", "Gradient-boosted bias regression"],
    ["Hub and storage", "Node.js, Socket.IO, SQLite", "Live messages, REST API, history"],
    ["Digital twin", "React, three.js; Flutter app", "3D view, map editor"],
    ["Deployment", "systemd services", "Start at boot, restart on failure"],
], col_w=[1.6, 3.4, 2.7], size=11, row_h=0.3, align=L_ * 3)
text(s, X0, 4.2, W, 0.5, "Also used: tripods, power banks, and a laser distance meter to "
     "survey anchors and calibrate antenna delay.", size=11.5, color=SLATE)

# =====================================================================================
# Results & Discussion
# =====================================================================================
s = new("Experimental Setup", "Results & Discussion")
caption(s, X0, Y0 - 0.08, W, "Tests; E-A to E-D on real UTIL data or the tuned simulator, "
        "E1–E5 on DW1000 hardware")
table(s, X0, Y0 + 0.22, W, [
    ["Test", "Data", "What it measures"],
    ["E-A", "Real UTIL links, 5-fold CV grouped by recording", "Distance error after correction"],
    ["E-B", "Held-out UTIL links, 3 anchors, 20,000 fixes", "2D error with one blocked link"],
    ["E-C", "Tuned simulator, 30 × 30 m warehouse, 5 anchors", "Complete engine incl. "
     "Kalman filter"],
    ["E-D", "UTIL flights, 3 anchor layouts", "TDoA comparison"],
    ["E1", "DW1000 hardware", "Ranging before/after antenna-delay calibration"],
    ["E2–E3", "6 × 6 m room, 25-point grid", "2D error, clear / metal"],
    ["E4–E5", "DW1000 hardware", "Walking route; simulator vs. measurement"],
], col_w=[0.8, 3.6, 3.3], size=11, row_h=0.32, align=C_ + L_ + L_)
text(s, X0, 4.45, W, 0.6, "**Metrics:** RMS distance error; 2D position RMSE, median (P50) "
     "and 90th percentile (P90). All results regenerate from fixed random seeds.", size=12)

s = new("Obstruction Is Not the Same as Error", "Results & Discussion")
caption(s, X0, Y0 - 0.08, 3.4, "Real DW1000 links by obstacle")
table(s, X0, Y0 + 0.22, 3.4, [
    ["Obstacle", "Bias (cm)", "Gap (dB)"],
    ["Clear path", "0.0", "13.09"],
    ["Foam", "−0.6", "10.64"],
    ["Cardboard", "−1.6", "10.61"],
    ["Plastic", "2.7", "11.39"],
    ["Wood cabinet", "6.7", "14.15"],
    ["Wood shelf", "15.8", "10.87"],
    ["Metal", "31.5", "23.62"],
], col_w=[1.4, 1.0, 1.0], size=11, row_h=0.29, bold_rows=(7,), align=L_ + C_ + C_)
figure(s, img("bias_vs_gap.png"), 5.5, Y0 - 0.1, 4.15, 2.95,
       "Learned bias curve: a step near 20 dB")
bullets(s, X0, 3.95, W, 1.2, [
    "Foam, cardboard and plastic block the path but add < 3 cm.",
    "Metal adds 31.5 cm and stands out in ΔP (23.6 vs 13.1 dB).",
    "A wooden shelf adds 15.8 cm but is invisible in ΔP: a 'blocked' flag is not enough.",
], size=12, space=2)

s = new("E-A: Range-Bias Correction", "Results & Discussion")
cw = (W - 0.3) / 3
for k, (big, note) in enumerate([
        ("9.54 cm", "RMS distance error, no correction"),
        ("8.48 cm", "Linear fit on ΔP (−11.1%)"),
        ("7.48 cm", "Learned model (−21.6%)")]):
    stat(s, X0 + k * (cw + 0.15), Y0 - 0.05, cw, 0.8, big, note)
figure(s, img("cv_bars.png"), X0 - 0.05, 1.9, 4.3, 3.25,
       "Remaining bias by material (held-out)")
bullets(s, 6.45, 2.0, 3.2, 3.1, [
    "Metal: 34.3 → 21.8 cm, almost all of the gain.",
    "Wood shelf: 20.2 → 19.4 cm; the gap cannot see wood.",
    "Cost: 2–3 cm over-correction on clear links.",
    "SNR as a second input: no gain (7.51 cm).",
], size=12, space=6)

s = new("E-B: Positioning with One Blocked Link", "Results & Discussion")
caption(s, X0, Y0 - 0.08, W, "2D error, 3 anchors, blocked link from a held-out real "
        "recording, 20,000 fixes (cm)")
table(s, X0, Y0 + 0.22, W, [
    ["Solver", "RMSE", "P50", "P90"],
    ["Least squares (LS)", "12.14", "4.88", "20.38"],
    ["Power-gap rule", "11.44", "4.97", "18.97"],
    ["Rule, aligned baseline", "10.83", "4.92", "17.48"],
    ["Learned bias model", "9.38", "4.42", "11.84"],
], col_w=[3.1, 1.5, 1.5, 1.5], size=11, row_h=0.28, bold_rows=(4,), align=L_ + C_ * 3)
figure(s, img("pos_cdf.png"), X0 - 0.05, 2.75, 3.9, 2.45, "CDF of 2D position error")
bullets(s, 6.1, 2.85, 3.55, 2.3, [
    "RMSE −22.7% and P90 −41.9% vs. LS; better in 9 of 10 seeds.",
    "Metal trials: 23.7 → 14.4 cm RMSE.",
    "With 3 anchors a down-weighted link still pulls the fix; subtracting the bias is what "
    "helps.",
], size=12, space=6)

s = new("E-C: Simulated Warehouse", "Results & Discussion")
caption(s, X0, Y0 - 0.08, 4.3, "Error after Kalman filter (cm)")
table(s, X0, Y0 + 0.22, 4.3, [
    ["NLOS mode", "Mean", "P90", "RMSE"],
    ["Warehouse with metal racks", "", "", ""],
    ["Rule", "36.8", "67.1", "42.8"],
    ["Learned", "16.2", "29.7", "19.0"],
    ["Learned, no gap alignment", "50.6", "82.6", "–"],
    ["Open floor (clear paths)", "", "", ""],
    ["Rule", "11.1", "22.2", "13.4"],
    ["Learned", "10.0", "21.0", "12.3"],
], col_w=[2.2, 0.7, 0.7, 0.7], size=10.5, row_h=0.26, bold_rows=(3,), section_rows=(1, 5),
    align=L_ + C_ * 3)
figure(s, img("sim_cdf.png"), 6.35, Y0 - 0.1, 3.3, 2.35, "Tracking-error CDFs")
text(s, 6.35, 3.25, 3.3, 0.5, "30 × 30 m, 5 anchors at 4.6 m, two 20 m rows of metal "
     "racks; 3 runs × 3000 readings", size=10, color=SLATE, align=PP_ALIGN.CENTER)
bullets(s, X0, 3.95, W, 1.2, [
    "Mean error −56% (36.8 → 16.2 cm); without gap alignment it rises to 50.6 cm.",
    "The Kalman filter cannot remove a persistent bias, so we correct before filtering.",
    "Engine cost: 1.72 ms per cycle against a 200 ms budget.",
], size=12, space=2)

s = new("E-D: TDoA Comparison", "Results & Discussion")
caption(s, X0, Y0 - 0.08, W, "TDoA extended Kalman filter on real UTIL flights")
table(s, X0, Y0 + 0.22, W, [
    ["Data", "Runs", "RMSE (m)", "Rejected"],
    ["UTIL constellation 1 (3D)", "6", "0.18–0.20", "0–0.1%"],
    ["UTIL constellation 2 (3D)", "6", "0.17–0.20", "0%"],
    ["UTIL constellation 3 (3D)", "5", "0.25–0.33", "3.1–4.8%"],
    ["UTIL constellation 3, flight 2", "1", "5.84 (diverged)", "16.9%"],
    ["Simulated warehouse (2D)", "3", "0.51–0.57", "9.1–10.1%"],
], col_w=[3.2, 0.9, 1.9, 1.7], size=11, row_h=0.27, align=L_ + C_ * 3)
figure(s, img("tdoa_traj.png"), X0, 2.95, 2.3, 2.25, "TDoA EKF vs. Vicon")
bullets(s, 4.55, 3.05, 5.1, 2.1, [
    "Chi-square gate rejects outliers; one constellation-3 flight diverged with no restart.",
    "Same warehouse: TDoA 0.51–0.57 m vs. DS-TWR 0.19 m.",
    "Choice: DS-TWR for small sites; TDoA for sites with many tags [16].",
], size=12, space=6)

s = new("Hardware Prototype and Digital Twin", "Results & Discussion")
px, py, pw, ph = figure(s, img("twin.png"), X0 - 0.05, Y0 - 0.1, 4.75, 2.6,
                        "Digital twin: green = clear, red = blocked link")
sections(s, X0, 3.55, 4.75, 1.6, [("Twin features:", [
    "Zones, geofence and stale-tag alerts; 1 s 'ghost' prediction",
    "2D map editor; Flutter mobile app",
])], size=11.5, hsize=12.5, space=2)
sections(s, 6.85, Y0 - 0.05, 2.8, 4.2, [("Hardware status:", [
    "4 nodes built; DS-TWR on all anchors",
    "E1: antenna delay calibrated to ±10 cm of the laser reference",
    "Live path: tag → Wi-Fi → Pi → twin",
    "Hotspot fix: beacon + direct sending, 5.1 vs 1.3 positions/s",
    "systemd services on the Pi; 86 automated tests pass",
])], size=11.5, hsize=13, space=4)

s = new("Hardware Accuracy", "Results & Discussion")
text(s, X0, Y0 + 0.28, W, 0.3, "6 × 6 m room • 3 anchors on 2 m tripods • "
     "25-point grid • E3: metal cabinet screens one anchor", size=10.5, color=SLATE)
table(s, X0, Y0 + 0.62, 4.6, [
    ["Scenario", "Method", "RMSE (cm)", "P90 (cm)"],
    ["Clear (E2)", "LS / rule", "6.9", "10.8"],
    ["", "Learned", "7.3", "11.2"],
    ["", "Learned + KF", "4.9", "7.5"],
    ["Metal (E3)", "Least squares", "34.7", "50.5"],
    ["", "Power-gap rule", "28.2", "44.0"],
    ["", "Learned", "12.8", "20.0"],
    ["", "Learned + KF", "9.9", "15.4"],
], col_w=[1.2, 1.6, 0.9, 0.9], size=11, row_h=0.29, bold_rows=(3, 7),
    align=L_ + L_ + C_ + C_)
bullets(s, 6.75, Y0 + 0.65, 2.9, 3.4, [
    "Behind metal: 34.7 → 9.9 cm.",
    "3 anchors give no spare link: fix lost in 3.3% / 15.7% of cycles.",
    "A 4th anchor: 3.9 / 5.4 cm, the cheapest upgrade.",
], size=12, space=6)

s = new("Summary of Results", "Results & Discussion")
caption(s, X0, Y0 - 0.08, W, "Headline results and where each comes from")
table(s, X0, Y0 + 0.22, W, [
    ["Measure", "Result", "Source"],
    ["Distance error (RMS)", "9.54 → 7.48 cm (−21.6%)", "Real data (E-A)"],
    ["Position RMSE, 1 blocked link", "12.14 → 9.38 cm (−22.7%)", "Real links (E-B)"],
    ["Position P90, same test", "20.38 → 11.84 cm (−41.9%)", "Real links (E-B)"],
    ["Mean error, warehouse", "36.8 → 16.2 cm (−56%)", "Simulator (E-C)"],
    ["Engine time per update", "1.72 ms (budget 200 ms)", "Laptop (E-C)"],
    ["TDoA EKF, UTIL const. 1–2", "0.17–0.20 m (3D)", "Real data (E-D)"],
    ["Ranging after calibration", "Within ±10 cm of laser", "Hardware (E1)"],
    ["Position RMSE, clear / metal", "4.9 / 9.9 cm", "Room tests (E2, E3)"],
    ["Hardware cost", "INR 28,820", "Item list"],
], col_w=[2.8, 2.9, 2.0], size=11, row_h=0.31, align=L_ + C_ + C_)

# =====================================================================================
# Conclusion & Future Scope
# =====================================================================================
s = new("Conclusion and Future Scope", "Conclusion & Future Scope")
sections(s, X0, Y0 - 0.05, W, 4.2, [
    ("Conclusion:", [
        "Complete low-cost UWB RTLS: ESP32 + DW1000 nodes, Raspberry Pi engine, live 3D twin.",
        "Learned model subtracts each distance's NLOS bias: −21.6% distance error on "
        "unseen real data.",
        "One blocked link: position RMSE −22.7%, P90 −41.9%; warehouse error more "
        "than halved.",
        "Obstruction is not error; the power gap reveals metal but not wood.",
    ]),
    ("Future scope:", [
        "Retrain with labelled local links from each new site.",
        "Add a 4th anchor; read a few CIR samples near the first path to detect wood.",
        "3D with anchors at different heights; IMU fusion; TDoA hardware for many-tag sites.",
    ]),
], size=12.5, hsize=14, space=3)

s = new("Limitations", "Conclusion & Future Scope")
bullets(s, X0, Y0 - 0.02, W, 4.1, [
    "The model was trained only on UTIL's DWM1000 boards, so each new site needs its "
    "clear-path gap ΔP_{0} measured.",
    "The power gap cannot see wooden obstacles.",
    "Every UTIL NLOS link is 3.94 m long, so how the bias changes with distance is unknown.",
    "Positions are 2D at an assumed tag height.",
], size=13.5, space=9)

s = new("Project Status", "Conclusion & Future Scope")
DONE = "Completed"
table(s, X0, Y0, W, [
    ["Phase", "Work", "Status"],
    ["Foundations", "Survey, theory, requirements, design", DONE],
    ["Software system", "Simulator, engine, hub, twin, mobile app, Pi deployment", DONE],
    ["Learned NLOS", "UTIL labelling, model, calibration, E-A to E-D", DONE],
    ["Hardware bring-up", "Firmware, wiring, Wi-Fi path, calibration (E1)", DONE],
], col_w=[1.8, 4.4, 1.5], size=11, row_h=0.3, align=L_ + L_ + C_)
tbl = s.shapes[-1].table
for i in range(1, 5):
    for r in tbl.cell(i, 2).text_frame.paragraphs[0].runs:
        r.font.bold = True
        r.font.color.rgb = GREEN
text(s, X0, 3.0, W, 0.4, [
    "Code, trained model and scripts: github.com/akshadlohiya/B-tech-project",
], size=12, space=4)

# =====================================================================================
# References: entry plus an italic note on why it matters, as in the format
# =====================================================================================
REFS = [
    ("F. Zafari, A. Gkelias, K. K. Leung, “A survey of indoor localization systems and "
     "technologies,” IEEE Commun. Surveys Tuts., 2019.",
     "Signal-strength methods reach about 1 m; UWB reaches centimetres."),
    ("M. F. R. Al-Okby et al., “UWB-based real-time indoor positioning systems: A "
     "comprehensive review,” Applied Sciences, 2024.",
     "Most recent UWB review; DW1000 designs dominate low-cost prototypes."),
    ("S. Gezici et al., “Localization via ultra-wideband radios,” IEEE Signal "
     "Process. Mag., 2005.",
     "UWB localization basics; multipath, NLOS and clock errors limit accuracy."),
    ("D. Dardari et al., “Ranging with ultrawide bandwidth signals in multipath "
     "environments,” Proc. IEEE, 2009.",
     "Ranging limits in multipath; an obstacle weakens or hides the first path."),
    ("D. Neirynck, E. Luk, M. McLaughlin, “An alternative double-sided two-way ranging "
     "method,” Proc. WPNC, 2016.",
     "The asymmetric DS-TWR formula our nodes use."),
    ("Decawave, “APS011: Sources of error in DW1000 based two-way ranging schemes,” "
     "Application note, 2014.",
     "DW1000 error sources: antenna delay, clock drift, NLOS."),
    ("Decawave, “DW1000 User Manual,” v2.18, 2017.",
     "Defines the total and first-path powers behind our power gap."),
    ("I. Güvenç, C.-C. Chong, “A survey on TOA based wireless localization and NLOS "
     "mitigation techniques,” IEEE Commun. Surveys Tuts., 2009.",
     "A persistent positive NLOS bias is not removed by averaging or filtering."),
    ("S. Marano et al., “NLOS identification and mitigation for localization based on UWB "
     "experimental data,” IEEE J. Sel. Areas Commun., 2010.",
     "Estimating the ranging error helps more than LOS/NLOS classification alone."),
    ("M. Kolakowski, J. Modelski, “First path component power based NLOS mitigation in UWB "
     "positioning system,” Proc. TELFOR, 2017.",
     "First-path power sorts links into classes; closest idea to ours, but discrete."),
    ("K. Bregar, M. Mohorčič, “Improving indoor localization using convolutional "
     "neural networks on computationally restricted devices,” IEEE Access, 2018.",
     "CNN on the CIR for NLOS; accurate, but needs the full CIR."),
    ("M. Stahlke et al., “NLOS detection using UWB channel impulse responses and "
     "convolutional neural networks,” Proc. ICL-GNSS, 2020.",
     "CNN-based NLOS detection from UWB CIRs."),
    ("S. Wang, N. S. Ahmad, “A comprehensive survey of CIR-based UWB NLOS identification and "
     "ranging error mitigation,” Comput. Electr. Eng., 2026.",
     "The strongest NLOS methods exploit the full CIR."),
    ("X. Yao, Z. Xu, G. Liu, “UWB indoor localization based on XGBoost NLOS identification "
     "and DS-TWR ranging,” Radioengineering, 2026.",
     "XGBoost NLOS classifier with DS-TWR and a Kalman filter."),
    ("R. Fan, X. Du, “NLOS error mitigation using weighted least squares and Kalman filter "
     "in UWB positioning,” arXiv:2205.05939, 2022.",
     "WLS + Kalman filter on DW1000 DS-TWR; down-weights rather than corrects."),
    ("S. Bottigliero et al., “A low-cost indoor real-time locating system based on TDOA "
     "estimation of UWB pulse sequences,” IEEE Trans. Instrum. Meas., 2021.",
     "Low-cost TDoA RTLS; motivates our TDoA comparison."),
    ("S. Krebs, T. Herter, “Ultra-wideband positioning system based on ESP32 and DWM3000 "
     "modules,” arXiv:2403.10194, 2024.",
     "ESP32-based UWB positioning; the published hardware closest to ours."),
    ("W. Zhao, A. Goudar, X. Qiao, A. P. Schoellig, “UTIL: An ultra-wideband "
     "time-difference-of-arrival indoor localization dataset,” Int. J. Robot. Res., 2024.",
     "Real DW1000 data with Vicon truth; trains and tests our bias model."),
    ("J. H. Friedman, “Greedy function approximation: A gradient boosting machine,” "
     "Ann. Statist., 2001.",
     "Gradient boosting, the basis of our bias regressor."),
    ("S. Kaufman et al., “Leakage in data mining: Formulation, detection, and avoidance,” "
     "ACM Trans. Knowl. Discov. Data, 2012.",
     "Target leakage; why we removed the distance feature."),
    ("D. R. Roberts et al., “Cross-validation strategies for data with temporal, spatial, "
     "hierarchical, or phylogenetic structure,” Ecography, 2017.",
     "Grouped cross-validation; why our folds are split by recording."),
    ("M. Grieves, J. Vickers, “Digital twin: Mitigating unpredictable, undesirable emergent "
     "behavior in complex systems,” Springer, 2017.",
     "The digital-twin concept behind our live 3D view."),
]
PER = 6
for part in range(0, len(REFS), PER):
    s = new("References" if part == 0 else "References (contd.)", "References")
    tf = textbox(s, X0, Y0 - 0.08, W, 4.25)
    for k, (ref, note) in enumerate(REFS[part:part + PER]):
        p = para(tf, k == 0)
        p.space_after = Pt(1)
        rich(p, f"[{part + k + 1}] {ref}", 10)
        p = tf.add_paragraph()
        p.space_after = Pt(8)
        rich(p, note, 9.5, CAP_BLUE, italic=True)

# =====================================================================================
# Closing
# =====================================================================================
s = prs.slides.add_slide(BLANK)
chrome(s, nav=False)
text(s, X0, 2.0, W, 1.2, ["Thank You", "Questions / Discussion"], size=28, color=NAVY,
     bold=True, font=SERIF, align=PP_ALIGN.CENTER, space=6)

# --- page numbers ---------------------------------------------------------------------
for k, tf in enumerate(_page_boxes, 1):
    rich(tf.paragraphs[0], str(k), 8, FOOT)

prs.save(OUT)
print(f"wrote {OUT} ({_state['n']} slides)")
