#!/usr/bin/env python3
"""
Build the one-page A4 CV of Ratan Kumar Patel  ->  ratan_patel_cv.pdf (+ ratan_patel_cv.png, 300 dpi)

Design = user's reference sample: white page, dark-green "— SECTION TITLE" headings, serif bold name,
DejaVu Sans body text (large x-height, readable), grey bordered side panel on the right, green date pills,
bordered skill chips, and a green-tinted highlight box for "Dark Web Analyst & Researcher".

Run:  python3 cv-source/build_cv.py
Deps: reportlab, pillow, pymupdf   (pip install --user --break-system-packages reportlab pillow pymupdf)
      system fonts: DejaVu Sans / DejaVu Serif  (/usr/share/fonts/truetype/dejavu)
"""
import io
import os
import sys

# tunable layout knobs (CLI overrides for quick experiments, e.g.  PANEL_W=190 BUL=7.9)
KNOBS = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)


def knob(name, default):
    return type(default)(KNOBS.get(name, default))


from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, HRFlowable, Paragraph, Spacer, Table, TableStyle
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_BASE = KNOBS.get("OUT") or ("ratan_patel_cv" if KNOBS.get("THEME", "dark") == "dark" else "ratan_patel_cv_print")
OUT_PDF = os.path.join(ROOT, _BASE + ".pdf")
OUT_PNG = os.path.join(ROOT, _BASE + ".png")
PHOTO = os.path.join(ROOT, "assets", "ratan_enhanced_photo.png")

# ----------------------------------------------------------------------------- fonts (DejaVu)
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
pdfmetrics.registerFont(TTFont("DJ", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DJ-B", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DJS-B", os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")))
pdfmetrics.registerFontFamily("DJ", normal="DJ", bold="DJ-B", italic="DJ", boldItalic="DJ-B")

FONT, FONT_B = "DJ", "DJ-B"

# ----------------------------------------------------------------------------- palette (green theme)
THEME = KNOBS.get("THEME", "dark")

PALETTES = {
    # deep-navy page + soft watercolour wash, mint→sky→lavender gradient text
    "dark": dict(
        PAGE_BG=("#0B1324", "#152238"), WASH=("#0B1324", ["#0F766E", "#5B21B6", "#0369A1"], 90),
        GREEN="#6EE7B7", GREEN_MID="#86EFAC", ACCENT="#6EE7B7", HEAD_GRAD=("#6EE7B7", "#7DD3FC"),
        NAME_GRAD=("#A7F3D0", "#7DD3FC", "#C4B5FD"), NAME_INK="#F8FAFC", KW="#6EE7B7", ORG="#C4B5FD",
        NAVY="#0A1120", BAND_HEAD="#FFFFFF", MINT="#C4B5FD", BAND_TEXT="#CBD5E1",
        DW_BORDER="#A78BFA", DW_BAR="#A78BFA", TITLE_DW="#C4B5FD", NAVY_LINK="#7DD3FC",
        INK="#F1F5F9", BODY="#CBD5E1", MUTED="#94A3B8", LINE="#2B3B57", CONTACT="#B6C2D6",
        PANEL_BG="#142036", PANEL_BORDER="#2B3B57", WHITE_BOX="#1B2942", CHIP_BG="#1B2942", CHIP_BORDER="#475569",
        PILL_BG="#1E1B4B", PILL_TEXT="#C4B5FD", DW_CHIP_TEXT="#DDD6FE", DW_CHIP_BG="#2E1065", DW_CHIP_BORDER="#A78BFA",
        GREEN_BOX_BG="#14532D", GREEN_BOX_BORDER="#22C55E", BADGE_BG="#22C55E", BADGE_TEXT="#052E16",
        PHOTO_BORDER="#22C55E",
    ),
    # white print version: same design, soft pastel wash, green→teal gradient headings
    "light": dict(
        PAGE_BG=None, WASH=("#FFFFFF", ["#A7F3D0", "#DDD6FE", "#BAE6FD"], 70),
        GREEN="#166534", GREEN_MID="#15803D", ACCENT="#16A34A", HEAD_GRAD=("#15803D", "#0E7490"),
        NAME_GRAD=("#0B1220", "#15803D", "#0E7490"), NAME_INK="#0B1220", KW="#15803D", ORG="#6D28D9",
        NAVY="#F5F3FF", BAND_HEAD="#4C1D95", MINT="#6D28D9", BAND_TEXT="#374151",
        DW_BORDER="#8B5CF6", DW_BAR="#8B5CF6", TITLE_DW="#6D28D9", NAVY_LINK="#1D4ED8",
        INK="#0F172A", BODY="#1F2937", MUTED="#64748B", LINE="#D5DAE0", CONTACT="#374151",
        PANEL_BG="#F4F5F7", PANEL_BORDER="#CDD3D9", WHITE_BOX="#FFFFFF", CHIP_BG="#FFFFFF", CHIP_BORDER="#94A3B8",
        PILL_BG="#EDE9FE", PILL_TEXT="#5B21B6", DW_CHIP_TEXT="#5B21B6", DW_CHIP_BG="#EDE9FE", DW_CHIP_BORDER="#A78BFA",
        GREEN_BOX_BG="#F0FDF4", GREEN_BOX_BORDER="#86EFAC", BADGE_BG="#166534", BADGE_TEXT="#FFFFFF",
        PHOTO_BORDER="#2F855A",
    ),
}
_P = PALETTES[THEME if THEME in PALETTES else "dark"]
PAGE_BG = _P["PAGE_BG"]
for _k, _v in _P.items():
    if _k not in ("PAGE_BG", "WASH"):
        globals()[_k] = colors.HexColor(_v) if (isinstance(_v, str) and _v) else (None if _v is None else _v)
WASH = _P["WASH"]
BAND_BORDER = DW_BORDER


def hx(c):
    """'#rrggbb' for a reportlab colour (for Paragraph markup)."""
    return "#" + c.hexval()[2:]



PAGE_W, PAGE_H = A4
M_L = M_R = 30
M_T = 21
M_B = 14
CONTENT_W = PAGE_W - M_L - M_R

COL_GAP = 10
PANEL_W = knob("PANEL_W", 190)
LEFT_W = CONTENT_W - PANEL_W - COL_GAP
STRIP = knob("STRIP", 1)
PUBS_PANEL = knob("PUBS_PANEL", 1)
PANEL_IN = PANEL_W - 2 * 8

# ----------------------------------------------------------------------------- helpers
def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def st(name, **kw):
    base = dict(fontName=FONT, fontSize=8.4, leading=11.0, textColor=BODY)
    base.update(kw)
    return ParagraphStyle(name, **base)


def P(text, style):
    return Paragraph(esc(text), style)


def PM(markup, style):
    """Paragraph from already-escaped markup."""
    return Paragraph(markup, style)


S_NAME = st("name", fontName="DJS-B", fontSize=18.5, leading=21.5, textColor=NAME_INK)
S_TITLE = st("title", fontName=FONT_B, fontSize=8.6, leading=10.8, textColor=INK)
S_CONTACT = st("contact", fontSize=7.4, leading=9.6, textColor=CONTACT)
S_BADGE_DARK = st("badge_dark", fontName=FONT_B, fontSize=7.4, leading=9, textColor=BADGE_TEXT, alignment=TA_CENTER)
S_BADGE_LIGHT = st("badge_light", fontName=FONT_B, fontSize=7.4, leading=9, textColor=GREEN, alignment=TA_CENTER)
S_BODY = st("body", fontSize=knob("BOD", 8.4), leading=knob("BOD", 8.4) * 1.3, textColor=BODY)
S_BULLET = st("bullet", fontSize=knob("BUL", 8.3), leading=knob("BUL", 8.3) * knob("BULR", 1.26), textColor=BODY, leftIndent=9, bulletIndent=-9,
              bulletFontName=FONT_B, bulletFontSize=knob("BUL", 8.3), bulletColor=ACCENT, spaceAfter=1.0)
S_ROLE = st("role", fontName=FONT_B, fontSize=9.6, leading=11.6, textColor=NAME_INK)
S_ORG = st("org", fontName=FONT_B, fontSize=8.0, leading=10.0, textColor=ORG)
S_PILL = st("pill", fontName=FONT_B, fontSize=7.3, leading=9, textColor=PILL_TEXT, alignment=TA_CENTER,
            backColor=PILL_BG, borderPadding=(2.5, 5, 2.5, 5), borderRadius=3)
S_BOX_T = st("box_t", fontName=FONT_B, fontSize=8.1, leading=10.1, textColor=INK)
S_BOX = st("box", fontSize=7.6, leading=9.6, textColor=BODY)
S_STAT_N = st("stat_n", fontName=FONT_B, fontSize=12, leading=14, textColor=GREEN_MID)
S_STAT_C = st("stat_c", fontSize=6.6, leading=8.2, textColor=MUTED)
S_DW_BODY = st("dw_body", fontSize=8.3, leading=10.8, textColor=BAND_TEXT)
S_DW_TOOLS = st("dw_tools", fontSize=7.4, leading=9.6, textColor=BAND_TEXT)
S_CARD_T = st("card_t", fontName=FONT_B, fontSize=8.5, leading=10.5, textColor=INK)
S_CARD_SUB = st("card_sub", fontName=FONT_B, fontSize=7.5, leading=9.3, textColor=GREEN)
S_CARD_BODY = st("card_body", fontSize=7.2, leading=9.1, textColor=MUTED)
S_CARD_LINK = st("card_link", fontName=FONT_B, fontSize=7.3, leading=9.3, textColor=NAVY_LINK)
S_TBL_H = st("tbl_h", fontName=FONT_B, fontSize=7.4, leading=9.0, textColor=GREEN)
S_TBL = st("tbl", fontSize=7.2, leading=9.0, textColor=BODY)
S_FOOT = st("foot", fontSize=6.9, leading=8.6, textColor=MUTED)
S_FOOT_R = st("foot_r", fontSize=6.9, leading=8.6, textColor=MUTED, alignment=TA_RIGHT)


# ----------------------------------------------------------------------------- custom flowables
_GT_CACHE = {}


def _gradient_png(text, font_name, size, grad_hexes):
    """Render 'text' filled with a horizontal watercolour gradient -> PNG path (cached)."""
    from PIL import Image as PILImage, ImageFont
    key = (text, font_name, round(size, 2), tuple(grad_hexes))
    if key in _GT_CACHE:
        return _GT_CACHE[key]
    S = 6  # px per pt  (~430 dpi)
    ttf = {"DJS-B": "DejaVuSerif-Bold.ttf", "DJ-B": "DejaVuSans-Bold.ttf", "DJ": "DejaVuSans.ttf"}[font_name]
    f = ImageFont.truetype(os.path.join(FONT_DIR, ttf), int(size * S))
    l, t, r, b = f.getbbox(text)
    ascent, _descent = f.getmetrics()
    w, h = max(1, r - l), max(1, b - t)
    # 1-D horizontal gradient
    cols = [tuple(int(hx_[1:][j:j + 2], 16) for j in (0, 2, 4)) for hx_ in grad_hexes]
    grad = PILImage.new("RGB", (w, 1))
    px = grad.load()
    n = len(cols) - 1
    for x in range(w):
        u = (x / max(1, w - 1)) * n
        i = min(int(u), n - 1) if n else 0
        f_ = u - i if n else 0
        px[x, 0] = tuple(int(cols[i][k] + (cols[i + 1][k] - cols[i][k]) * f_) for k in range(3)) if n else cols[0]
    grad = grad.resize((w, h))
    # text mask
    mask = PILImage.new("L", (w, h), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(mask).text((-l, -t), text, font=f, fill=255)
    out = PILImage.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    path = os.path.join(ROOT, "cv-source", "_gt_%s.png" % abs(hash(key)))
    out.save(path, optimize=True)
    _GT_CACHE[key] = (path, w / S, h / S, l / S, (b - ascent) / S)   # last = ink below baseline
    return _GT_CACHE[key]


def gradient_text(c, x, y, text, font, size, grad_cols):
    """Watercolour-gradient text: PNG overlay + invisible real text (stays selectable / ATS-readable)."""
    path, w, h, l, below = _gradient_png(text, font, size, tuple(grad_cols))
    c.saveState()
    c.setFont(font, size)
    c._code.append("3 Tr")               # text render mode 3 = invisible (keeps text selectable / ATS-readable)
    c.drawString(x, y, text)
    c._code.append("0 Tr")
    c.restoreState()
    # place the image so that its glyph baseline coincides with y
    c.drawImage(path, x + l, y - below, width=w, height=h, mask="auto")
    return stringWidth(text, font, size)


class GradientName(Flowable):
    """Big serif name filled with a watercolour gradient (still real, extractable text)."""

    def __init__(self, text, size=18.5, leading=21.5, grad=NAME_GRAD, font="DJS-B"):
        super().__init__()
        self.text, self.size, self.leading, self.grad, self.font = text, size, leading, grad, font

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return availWidth, self.leading

    def draw(self):
        gradient_text(self.canv, 0, 2.5, self.text, self.font, self.size, self.grad)


class DashHeading(Flowable):
    """'— SECTION TITLE' : em-dash + bold caps filled with a watercolour gradient (+ hairline)."""

    def __init__(self, text, size=11.2, color=GREEN, dash_color=ACCENT, rule=True,
                 rule_color=LINE, gap=3.5, grad=None):
        super().__init__()
        self.text = text.upper()
        self.fs = size
        self.color = color
        self.dash_color = dash_color
        self.rule = rule
        self.rule_color = rule_color
        self.gap = gap
        self.grad = grad or HEAD_GRAD

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        self.h = self.fs * 1.2 + self.gap
        return availWidth, self.h

    def draw(self):
        c = self.canv
        baseline = self.gap + 0.23 * self.fs
        if self.grad:
            gradient_text(c, 0, baseline, "— " + self.text, FONT_B, self.fs, self.grad)
        else:
            c.setFillColor(self.dash_color)
            c.setFont(FONT_B, self.fs)
            c.drawString(0, baseline, "—")
            dash_w = stringWidth("—", FONT_B, self.fs)
            c.setFillColor(self.color)
            c.drawString(dash_w + 1.5, baseline, self.text)
        if self.rule:
            c.setStrokeColor(self.rule_color)
            c.setLineWidth(0.6)
            c.line(0, 0.3, self.width, 0.3)


class SquarePhoto(Flowable):
    """Photo in a slightly rounded square with a thin green frame."""

    def __init__(self, img_path, size=62, radius=3, border=PHOTO_BORDER, border_w=1.2):
        super().__init__()
        self.img_path = img_path
        self.size = size
        self.radius = radius
        self.border = border
        self.border_w = border_w

    def wrap(self, availWidth, availHeight):
        return self.size, self.size

    def draw(self):
        c = self.canv
        s, r = self.size, self.radius
        c.saveState()
        c.setFillColor(colors.white)
        c.roundRect(0, 0, s, s, r, stroke=0, fill=1)
        p = c.beginPath()
        p.roundRect(0, 0, s, s, r)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(self.img_path, 0, 0, s, s, preserveAspectRatio=True, anchor="c", mask="auto")
        c.restoreState()
        c.saveState()
        c.setLineWidth(self.border_w)
        c.setStrokeColor(self.border)
        c.roundRect(0, 0, s, s, r, stroke=1, fill=0)
        c.restoreState()


class Chips(Flowable):
    """Bordered rectangular chips (tags) with wrapping."""

    def __init__(self, chips, font_size=7.0, h_pad=4.5, v_pad=2.0, gap=3.2, line_gap=3.2):
        super().__init__()
        self.chips = chips           # list of (text, fg, bg, border)
        self.fs = font_size
        self.hp, self.vp, self.gap, self.lg = h_pad, v_pad, gap, line_gap
        self.lines = []

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        self.chip_h = self.fs + 2 * self.vp + 0.8
        self.lines, line, x = [], [], 0
        for text, fg, bg, border in self.chips:
            w = stringWidth(text, FONT_B, self.fs) + 2 * self.hp
            if x and x + w > availWidth:
                self.lines.append(line)
                line, x = [], 0
            line.append((text, fg, bg, border, w))
            x += w + self.gap
        if line:
            self.lines.append(line)
        self.height = len(self.lines) * self.chip_h + (len(self.lines) - 1) * self.lg
        return self.width, self.height

    def draw(self):
        c = self.canv
        y = self.height - self.chip_h
        for line in self.lines:
            x = 0
            for text, fg, bg, border, w in line:
                c.setFillColor(bg)
                c.setStrokeColor(border)
                c.setLineWidth(0.6)
                c.rect(x, y, w, self.chip_h, stroke=1, fill=1)
                c.setFillColor(fg)
                c.setFont(FONT_B, self.fs)
                c.drawString(x + self.hp, y + self.vp, text)
                x += w + self.gap
            y -= self.chip_h + self.lg


class Probe(Flowable):
    """Invisible marker: records the y position of the last flowable (page-space) for fit debugging."""

    def __init__(self):
        super().__init__()
        self.y = None

    def wrap(self, availWidth, availHeight):
        return 0, 0

    def draw(self):
        self.y = self.canv.absolutePosition(0, 0)[1]


# ----------------------------------------------------------------------------- layout helpers
def box(flowables, width, bg=PANEL_BG, border=PANEL_BORDER, pad=7, lw=0.8, radius=3):
    t = Table([[flowables]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), lw, border),
        ("ROUNDEDCORNERS", [radius, radius, radius, radius]),
        ("LEFTPADDING", (0, 0), (-1, -1), pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), pad - 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad - 1),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def role(title, org, date, bullets, width):
    pill_w = 78
    head = Table([[P(title, S_ROLE), P(date, S_PILL)],
                  [P(org, S_ORG), ""]],
                 colWidths=[width - pill_w - 6, pill_w])
    head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (0, 0), 0),
        ("BOTTOMPADDING", (0, 0), (0, 0), 1.5),
        ("TOPPADDING", (0, 1), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 1.5),
    ]))
    out = [head]
    out += [Paragraph(esc(b), S_BULLET, bulletText="›") for b in bullets]
    return out


def icon(ch):
    return '<font color="%s">%s</font> ' % (ACCENT.hexval().replace("0x", "#"), ch)


# ----------------------------------------------------------------------------- content
SUMMARY = ("EC-Council CEH v12-certified Offensive Security Practitioner, AI Red Teamer, Dark Web Researcher "
           "and Technical Trainer with 10+ years in security, including 6+ years of front-line exposure across "
           "VAPT, OWASP Web/API security, red-team adversary emulation, enterprise vulnerability assessment and "
           "dark-web threat intelligence. Creator of RATAN OS, RatanSec (139-tool AI security agent with scope "
           "allow-lists and human-approval gates), and VAJRA v1.0. Proven track record of training 500+ "
           "professionals and students across six offensive cyber lab environments.")

STATS = [("10+ Years", "Security & Training (6+ front-line)"),
         ("500+", "Professionals & students trained"),
         ("139 Tools", "Integrated in RatanSec AI Agent"),
         ("5+ Repos", "Open-source security OS & labs")]

HIGHLIGHT = ["CEH v12", "10+ years", "6+ years", "139-tool", "500+"]


def summary_markup():
    m = esc(SUMMARY)
    for kw in HIGHLIGHT:
        m = m.replace(esc(kw), '<b><font color="%s">%%s</font></b>' % hx(KW) % esc(kw), 1)
    return m


ROLES = [
    dict(title="Ethical Hacker & AI Red Team Lead", org="Swastik Equator · New Delhi", date="2024 – Present",
         bullets=[
             "Conducting authorized Web/API, network, and cloud environment VAPT assessments; validating vulnerabilities and delivering actionable remediation guidance.",
             "Engineered RATAN OS and RatanSec, a 139-tool AI-assisted security console featuring strict scope allow-lists, rules-of-engagement checks, and human-approval gates.",
             "Authoring AI/LLM red-teaming curricula covering prompt injection, jailbreak testing, and agentic tool containment alongside OWASP, Metasploit, and Burp Suite labs.",
             "Training 500+ students and working professionals through intensive corporate workshops and practical Capture The Flag (CTF) security simulations.",
         ]),
    dict(title="Ethical Hacking Trainer & Security Consultant", org="Appin Technology", date="2020 – 2024",
         bullets=[
             "Executed manual and automated vulnerability assessments and penetration testing across network perimeters, firewalls, and enterprise web applications.",
             "Reviewed threat patterns and firewall policies; authored executive security assessment reports with prioritized risk-mitigation recommendations.",
             "Supported enterprise security operations through security monitoring, exploit validation, and compliance audit documentation.",
         ]),
    dict(title="Ethical Hacking Trainer", org="Cyber Huntez · Lucknow", date="2014 – 2020",
         bullets=[
             "Delivered hands-on ethical hacking instruction across network, web, and Linux system exploitation using structured lab exercises.",
             "Built exploit-first virtual lab environments and mentored aspiring practitioners in responsible vulnerability discovery and safe exploitation practices.",
             "Developed practical courseware and guided learners through regional CTF challenges and applied capstone projects.",
         ]),
]

DARK_WEB_HEAD = "Dark Web Analyst & Researcher"
DARK_WEB_BODY = ("Tor-based OSINT on dark-web forums, marketplaces and leak sites — tracking leaked "
                 "credentials, data dumps and TTPs.")

# Every tool below is one the user has actually used (from his Dark-Web Tools & OSINT reference sheet).
DARK_WEB_TOOLS = [
    ("Search & Discovery", ["Tor Browser", "Ahmia", "Haystack", "Tor66", "Torch", "Onion Engine",
                            "Hidden Wiki", "Onion.live", "Tor.link", "TOR2web"]),
    ("Breach & Leak Intel", ["Have I Been Pwned", "DeHashed", "LeakOSINT", "Library of Leaks",
                             "Telegram bots", "Aleph"]),
    ("Research & OPSEC", ["DeepDarkCTI", "DarkwebDaily", "TorCrawl.py", "PGP Tools", "Privacy Tools",
                          "Kali Linux"]),
]


def dark_web_tools_markup():
    lines = []
    for label, items in DARK_WEB_TOOLS:
        lines.append('<font color="%s"><b>%%s:</b></font> %%s' % hx(MINT)
                     % (esc(label), " · ".join(esc(t) for t in items)))
    return "<br/>".join(lines)


EDU = [
    ("MS — Cybersecurity & Information Assurance", "Western Governors University, USA · 2023"),
    ("Post Graduate Diploma — Computer Applications", "Board of Technical Education, U.P. · 2013"),
]

SKILL_CHIPS = [
    ("AI Security", INK, CHIP_BG, CHIP_BORDER),
    ("LLM Red Teaming", INK, CHIP_BG, CHIP_BORDER),
    ("Agentic AI Security", INK, CHIP_BG, CHIP_BORDER),
    ("Prompt Injection", INK, CHIP_BG, CHIP_BORDER),
    ("VAPT", INK, CHIP_BG, CHIP_BORDER),
    ("OWASP Top 10", INK, CHIP_BG, CHIP_BORDER),
    ("API Security", INK, CHIP_BG, CHIP_BORDER),
    ("Red Teaming", INK, CHIP_BG, CHIP_BORDER),
    ("Network Pentest", INK, CHIP_BG, CHIP_BORDER),
    ("Incident Response", INK, CHIP_BG, CHIP_BORDER),
    ("CTF Design", INK, CHIP_BG, CHIP_BORDER),
    ("Dark Web Analysis", DW_CHIP_TEXT, DW_CHIP_BG, DW_CHIP_BORDER),
    ("OSINT / Threat Intel", DW_CHIP_TEXT, DW_CHIP_BG, DW_CHIP_BORDER),
]

TOOLS = [
    ("Offensive", "Metasploit · Nmap · Burp Suite · Wireshark · Aircrack-ng · Nuclei · SQLMap"),
    ("Scanners & OS", "Nessus · OWASP ZAP · Kali Linux · Parrot OS · RATAN OS"),
    ("Virtual Labs", "VAPT Lab · Exploit Lab · OWASP API Lab · Wireless Lab · CTF Arena · Linux Lab"),
]

PUBS = [
    ("Cybersecurity & Ethical Hacking Course Handbook",
     "CMU MSIS-modelled offensive/defensive guide covering cryptography, PKI, Kerberos, OAuth 2.0, "
     "Federated SSO & AI/LLM Red Teaming bootcamps."),
]

PROJECTS = [
    ("RATAN OS & Cloud VM", "Open-Source Security Distro · Shell",
     "Compact Kali-based live environment and cloud pentesting VM engineered for low-resource offensive "
     "tooling and live training engagements.", "github.com/Ratan-patel/ratan-os"),
    ("RatanSec & VAJRA v1.0", "Agentic AI Security · 139 Tools",
     "AI-assisted security console (139 authorized tools) with scope allow-lists and human-approval gates, "
     "plus VAJRA 32-tool Termux agent.", "github.com/Ratan-patel/Ratan-patel.github.io"),
    ("Red-Team Lab & Portfolio", "Interactive Cyber Range · HTML/TS",
     "Browser-based hacking simulator, OWASP Web/API adversary-simulation courses, agent-starter templates, "
     "and CMU-modelled handbook.", "ratan-patel.github.io"),
]


# ----------------------------------------------------------------------------- build
def build():
    # crisp photo for high-res output (720 px ≈ 800 dpi at print size)
    from PIL import Image as PILImage
    im = PILImage.open(PHOTO).convert("RGB")
    im = im.resize((720, 720), PILImage.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=92, optimize=True)
    photo_path = os.path.join(ROOT, "cv-source", "_photo_small.jpg")
    with open(photo_path, "wb") as f:
        f.write(buf.getvalue())

    # soft watercolour wash background (blurred pastel blobs on the base colour)
    from PIL import Image as PILImage, ImageFilter, ImageDraw
    base_hex, blob_hexes, blob_alpha = WASH
    W_, H_ = 900, 1273
    wash = PILImage.new("RGB", (W_, H_), tuple(int(colors.HexColor(base_hex).hexval()[2:][i:i + 2], 16) for i in (0, 2, 4)))
    blob = PILImage.new("RGBA", (W_, H_), (0, 0, 0, 0))
    dr = ImageDraw.Draw(blob)
    spots = [(-120, -80, 520), (620, 120, 480), (80, 620, 560), (560, 920, 520), (-60, 1050, 420)]
    for i, (cx, cy, r) in enumerate(spots):
        hx_ = blob_hexes[i % len(blob_hexes)]
        rgb = tuple(int(hx_[1:][j:j + 2], 16) for j in (0, 2, 4))
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb + (blob_alpha,))
    blob = blob.filter(ImageFilter.GaussianBlur(110))
    wash = PILImage.alpha_composite(wash.convert("RGBA"), blob).convert("RGB")
    wash_path = os.path.join(ROOT, "cv-source", "_wash_%s.jpg" % THEME)
    wash.save(wash_path, format="JPEG", quality=82, optimize=True)

    doc = BaseDocTemplate(OUT_PDF, pagesize=A4, leftMargin=M_L, rightMargin=M_R, topMargin=M_T,
                          bottomMargin=M_B, title="Ratan Kumar Patel — CEH v12 | AI Red Team Lead | Dark Web Researcher",
                          author="Ratan Kumar Patel",
                          subject="Cybersecurity Practitioner · AI Red Team Lead & Ethical Hacking Trainer · Dark Web Analyst & Researcher")
    frame = Frame(M_L, M_B, CONTENT_W, PAGE_H - M_T - M_B, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0, id="main")
    def on_page(c, doc_):
        c.saveState()
        c.drawImage(wash_path, 0, 0, PAGE_W, PAGE_H, preserveAspectRatio=False, mask=None)
        c.setFillColor(GREEN)
        c.rect(0, PAGE_H - 7, PAGE_W, 7, stroke=0, fill=1)
        c.setFillColor(ACCENT)
        c.rect(0, PAGE_H - 9.5, PAGE_W, 2.5, stroke=0, fill=1)
        c.restoreState()

    doc.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=on_page)])

    story = []

    # ---- header: photo | name / title / contacts | badges
    name_cell = [
        GradientName("RATAN KUMAR PATEL"),
        Spacer(1, 0.5),
        PM(icon("●") + "<b>Cybersecurity Practitioner · AI Red Team Lead</b>", S_TITLE),
        PM(icon("●") + "<b>Ethical Hacking Trainer · <font color=\"%s\">Dark Web Analyst &amp; Researcher</font></b>" % hx(TITLE_DW), S_TITLE),
        Spacer(1, 2),
        PM(icon("⌂") + "South Extension, New Delhi &nbsp;&nbsp; " + icon("☎") + "+91 8700914564 &nbsp;&nbsp; "
           + icon("✈") + "Indian Passport (Valid 2029)", S_CONTACT),
        PM(icon("✉") + "patelratan460@gmail.com &nbsp;&nbsp; " + icon("♁") +
           "ratan-patel.github.io · github.com/Ratan-patel &nbsp;&nbsp; English, Hindi", S_CONTACT),
    ]

    def badge(text, style, width, bg, border=None):
        b = Table([[P(text, style)]], colWidths=[width], rowHeights=[15])
        ts = [("BACKGROUND", (0, 0), (-1, -1), bg),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
              ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
              ("ROUNDEDCORNERS", [3, 3, 3, 3])]
        if border is not None:
            ts.append(("BOX", (0, 0), (-1, -1), 0.8, border))
        b.setStyle(TableStyle(ts))
        return b

    badge_cell = [badge("READY TO JOIN", S_BADGE_DARK, 92, BADGE_BG), Spacer(1, 4),
                  badge("CEH V12 CERTIFIED", S_BADGE_LIGHT, 92, GREEN_BOX_BG, GREEN_BOX_BORDER)]
    badges = Table([[badge_cell]], colWidths=[96])
    badges.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    badges.hAlign = "RIGHT"

    photo = SquarePhoto(photo_path, size=64)
    header = Table([[photo, name_cell, badges]],
                   colWidths=[74, CONTENT_W - 74 - 100, 100])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 10),
        ("RIGHTPADDING", (1, 0), (2, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    pr_hdr = Probe()
    story += [header, pr_hdr, Spacer(1, 5), HRFlowable(width="100%", thickness=1.1, color=GREEN, spaceAfter=5)]

    # ---- stats strip
    cells, widths = [], []
    for i, (num, cap) in enumerate(STATS):
        cells.append([P(num, S_STAT_N), P(cap, S_STAT_C)])
        widths.append(CONTENT_W / 4.0)
    strip = Table([cells], colWidths=widths)
    strip.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
        ("LINEAFTER", (0, 0), (-2, -1), 0.5, LINE),
        ("BACKGROUND", (0, 0), (-1, -1), GREEN_BOX_BG),
    ]))
    pr_strip = Probe()
    if STRIP:
        story += [strip, pr_strip, Spacer(1, 5)]

    # ---- DARK WEB highlight box (green tint, full width)
    dw_inner = [
        DashHeading(DARK_WEB_HEAD, size=9.8, rule=False, gap=2, color=BAND_HEAD, dash_color=MINT, grad=None),
        P(DARK_WEB_BODY, S_DW_BODY),
        Spacer(1, 1.5),
        PM(dark_web_tools_markup(), S_DW_TOOLS),
    ]
    dw = Table([[dw_inner]], colWidths=[CONTENT_W])
    dw.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("LINEBEFORE", (0, 0), (0, 0), 3.5, DW_BAR),
        ("BOX", (0, 0), (-1, -1), 0.9, DW_BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    pr_dw = Probe()
    story += [dw, pr_dw, Spacer(1, 7)]

    # ---- left column: summary, experience, publications
    left = [DashHeading("Professional Summary"), Spacer(1, 3.5), PM(summary_markup(), S_BODY), Spacer(1, 5),
            DashHeading("Professional Experience"), Spacer(1, 4)]
    for i, r in enumerate(ROLES):
        left += role(r["title"], r["org"], r["date"], r["bullets"], LEFT_W)
        left.append(Spacer(1, 4.5 if i < len(ROLES) - 1 else 5))
    pubs = []
    for t, d in PUBS:
        pubs += [P(t, S_BOX_T), Spacer(1, 1.5), P(d, S_BOX)]
    if not PUBS_PANEL:
        left += [DashHeading("Publications & Courses"), Spacer(1, 4)]
        left.append(box(pubs, LEFT_W, pad=7))
    pr_left = Probe()
    left.append(pr_left)

    # ---- right panel (grey bordered): education, certifications, skills, tools
    rp = [DashHeading("Education", size=9.2, gap=1.6), Spacer(1, 3)]
    for i, (t, s_) in enumerate(EDU):
        rp += [P(t, S_BOX_T), P(s_, S_BOX)]
        if i < len(EDU) - 1:
            rp.append(Spacer(1, 3))
    rp.append(Spacer(1, 5))

    rp += [DashHeading("Certifications & Bug Bounty", size=9.2, gap=1.6), Spacer(1, 3),
           P("CEH v12 — EC-Council", S_BOX_T),
           P("ECC92840 · Valid Jul 2024 – Jul 2027", S_BOX),
           Spacer(1, 2),
           PM('<b><font color="%s">Bug Bounty Platforms:</font></b> Synack · Bugcrowd · HackerOne' % hx(KW), S_BOX),
           Spacer(1, 5)]

    rp += [DashHeading("Core Skills", size=9.2, gap=1.6), Spacer(1, 3), Chips(SKILL_CHIPS, font_size=knob("CHIPS", 6.8)), Spacer(1, 5.5)]

    rp += [DashHeading("Security Tools & Labs", size=9.2, gap=1.6), Spacer(1, 3)]
    cols_tools = [[x.strip() for x in v.split("·")] for _, v in TOOLS]
    n_rows = max(len(c) for c in cols_tools)
    trows = [[P(k, S_TBL_H) for k, _ in TOOLS]]
    for ri in range(n_rows):
        trows.append([P(c[ri], S_TBL) if ri < len(c) else "" for c in cols_tools])
    cw = PANEL_IN / 3.0
    tt = Table(trows, colWidths=[cw] * 3)
    tt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN_BOX_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOX", (0, 0), (-1, -1), 0.6, PANEL_BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, PANEL_BORDER),
        ("INNERGRID", (0, 0), (-1, 0), 0.5, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 1.0), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.0),
    ]))
    rp += [tt]
    if PUBS_PANEL:
        rp += [Spacer(1, 5.5), DashHeading("Publications & Courses", size=9.2, gap=1.6), Spacer(1, 3)]
        rp.append(box(pubs, PANEL_IN, bg=WHITE_BOX, border=PANEL_BORDER, pad=6))
    pr_rp = Probe()
    rp.append(pr_rp)

    panel = box(rp, PANEL_W, bg=PANEL_BG, border=PANEL_BORDER, pad=7, lw=0.9, radius=4)

    # ---- project cards (full width, below the columns)
    pgap = 8
    card_w = (CONTENT_W - 2 * pgap) / 3
    prow, pwidths = [], []
    for i, (t, sub, body, link) in enumerate(PROJECTS):
        # break long links after the user-name segment instead of mid-word
        link_markup = esc(link).replace("Ratan-patel/Ratan-patel.github.io",
                                        "Ratan-patel/<br/>Ratan-patel.github.io")
        prow.append(box([P(t, S_CARD_T), P(sub, S_CARD_SUB), Spacer(1, 1.5), P(body, S_CARD_BODY),
                         Spacer(1, 1.5), PM(link_markup, S_CARD_LINK)], card_w, pad=6))
        pwidths.append(card_w)
        if i < 2:
            prow.append("")
            pwidths.append(pgap)
    proj = Table([prow], colWidths=pwidths)
    proj.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))

    cols = Table([[left, panel]], colWidths=[LEFT_W, PANEL_W])
    cols.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    pr_cols = Probe()
    story += [cols, pr_cols, Spacer(1, 5),
              DashHeading("Selected Open-Source & Security Projects (GitHub)"), Spacer(1, 4),
              proj, Spacer(1, 4)]

    # ---- footer
    foot = Table([[P("Ratan Kumar Patel — Cybersecurity Practitioner | Contact: +91 8700914564", S_FOOT),
                   P("Page 1 of 1", S_FOOT_R)]], colWidths=[CONTENT_W - 70, 70])
    foot.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LINEABOVE", (0, 0), (-1, 0), 0.6, LINE),
    ]))
    probe = Probe()
    story += [foot, probe]

    doc.build(story)
    print("leftover (pt above bottom margin):", None if probe.y is None else round(probe.y - M_B, 1))
    for nm, pr in [("after header", pr_hdr), ("after strip", pr_strip), ("after dw", pr_dw), ("left end", pr_left), ("panel end", pr_rp), ("after cols", pr_cols)]:
        print("  y", nm, None if pr.y is None else round(pr.y, 1))

    # ---- PNG preview (300 dpi)
    try:
        import pymupdf
        d = pymupdf.open(OUT_PDF)
        pix = d[0].get_pixmap(dpi=300)
        pix.save(OUT_PNG)
        print("pages:", d.page_count)
    except Exception as e:  # pragma: no cover
        print("png preview skipped:", e)
    print("written:", OUT_PDF, os.path.getsize(OUT_PDF), "bytes")
    print("written:", OUT_PNG, os.path.getsize(OUT_PNG), "bytes")


if __name__ == "__main__":
    build()
