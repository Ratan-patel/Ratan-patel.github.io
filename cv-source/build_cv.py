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
import tempfile

# tunable layout knobs (CLI overrides for quick experiments, e.g.  PANEL_W=190 BUL=7.9)
KNOBS = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)


def knob(name, default):
    return type(default)(KNOBS.get(name, default))


from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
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
_BASE = KNOBS.get("OUT") or ("ratan_patel_cv" if KNOBS.get("THEME", "light") == "light" else "ratan_patel_cv_dark")
OUT_PDF = os.path.join(ROOT, _BASE + ".pdf")
OUT_PNG = os.path.join(ROOT, _BASE + ".png")
OUT_WEBP = os.path.join(ROOT, _BASE + ".webp")
PHOTO = os.path.join(ROOT, "assets", "ratan_enhanced_photo.png")
_TMP_DIR = None

# ----------------------------------------------------------------------------- fonts (DejaVu)
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
pdfmetrics.registerFont(TTFont("DJ", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DJ-B", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DJS-B", os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")))
pdfmetrics.registerFontFamily("DJ", normal="DJ", bold="DJ-B", italic="DJ", boldItalic="DJ-B")

FONT, FONT_B = "DJ", "DJ-B"

# ----------------------------------------------------------------------------- palette (green theme)
THEME = KNOBS.get("THEME", "light")   # default = white background

PALETTES = {
    # deep-navy page + soft watercolour wash, mint→sky→lavender gradient text
    "dark": dict(
        PAGE_BG="#0F1A2E", WASH=None,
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
        PAGE_BG=None, WASH=None,
        GREEN="#166534", GREEN_MID="#15803D", ACCENT="#16A34A", HEAD_GRAD=("#15803D", "#0E7490"),
        NAME_GRAD=("#0B1220", "#15803D", "#0E7490"), NAME_INK="#0B1220", KW="#15803D", ORG="#6D28D9",
        NAVY="#FFFFFF", BAND_HEAD="#5B21B6", MINT="#6D28D9", BAND_TEXT="#374151",
        DW_BORDER="#CDD3D9", DW_BAR="#FFFFFF", TITLE_DW="#6D28D9", NAVY_LINK="#1D4ED8",
        INK="#0F172A", BODY="#1F2937", MUTED="#64748B", LINE="#D5DAE0", CONTACT="#374151",
        PANEL_BG="#F4F5F7", PANEL_BORDER="#CDD3D9", WHITE_BOX="#FFFFFF", CHIP_BG="#FFFFFF", CHIP_BORDER="#94A3B8",
        PILL_BG="#FFFFFF", PILL_TEXT="#5B21B6", DW_CHIP_TEXT="#5B21B6", DW_CHIP_BG="#FFFFFF", DW_CHIP_BORDER="#94A3B8",
        GREEN_BOX_BG="#FFFFFF", GREEN_BOX_BORDER="#CDD3D9", BADGE_BG="#FFFFFF", BADGE_TEXT="#15803D",
        PHOTO_BORDER="#CDD3D9",
    ),
}
_P = PALETTES[THEME if THEME in PALETTES else "light"]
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
M_T = 16
M_B = 10
CONTENT_W = PAGE_W - M_L - M_R

COL_GAP = 10
PANEL_W = knob("PANEL_W", 184)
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
S_CONTACT = st("contact", fontSize=6.7, leading=8.9, textColor=CONTACT)
S_BADGE_DARK = st("badge_dark", fontName=FONT_B, fontSize=7.4, leading=9, textColor=BADGE_TEXT, alignment=TA_CENTER)
S_BADGE_LIGHT = st("badge_light", fontName=FONT_B, fontSize=7.4, leading=9, textColor=GREEN, alignment=TA_CENTER)
S_BODY = st("body", fontSize=knob("BOD", 8.2), leading=knob("BOD", 8.2) * 1.28, textColor=BODY)
S_BULLET = st("bullet", fontSize=knob("BUL", 8.1), leading=knob("BUL", 8.1) * knob("BULR", 1.24), textColor=BODY, leftIndent=9, bulletIndent=-9,
              bulletFontName=FONT_B, bulletFontSize=knob("BUL", 8.1), bulletColor=ACCENT, spaceAfter=1.0)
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
S_CARD_BODY = st("card_body", fontSize=7.0, leading=8.8, textColor=MUTED)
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
    tmp_dir = _TMP_DIR or os.path.join(ROOT, "cv-source")
    path = os.path.join(tmp_dir, "_gt_%s.png" % abs(hash(key)))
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


def _ac(hexv, a=1.0):
    """Hex colour with alpha (for the holo rings/glow)."""
    h = hexv.lstrip("#")
    return colors.Color(int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, alpha=a)


class HoloPhoto(Flowable):
    """Website holo-stage portrait, print version: violet/mint/cyan 3D gyroscope rings with
    satellite nodes, targeting reticle, HUD corner brackets, TOR_OSINT / CEH badges and a
    'TRACE THE DARK WEB.' tag band — all vector-sharp at any print resolution."""

    def __init__(self, img_path, box=100, photo=72, radius=4):
        super().__init__()
        self.img_path = img_path
        self.box, self.photo, self.radius = box, photo, radius

    def wrap(self, availWidth, availHeight):
        return self.box, self.box

    def _ring(self, c, cx, cy, rx, ry, rot, col, width, dash=None, sats=()):
        c.saveState()
        c.translate(cx, cy)
        c.rotate(rot)
        c.setStrokeColor(col)
        c.setLineWidth(width)
        if dash:
            c.setDash(dash[0], dash[1])
        c.ellipse(-rx, -ry, rx, ry, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(col)
        for sx, sy, sr in sats:
            c.circle(sx, sy, sr, stroke=0, fill=1)
        c.restoreState()

    def draw(self):
        c = self.canv
        b, s, r = self.box, self.photo, self.radius
        cx = cy = b / 2.0
        x0 = y0 = (b - s) / 2.0
        violet = _ac("#7B5CFF", 0.55)
        mint = _ac("#00B894" if THEME == "light" else "#00FFC8", 0.55)
        cyan = _ac("#00A8C5" if THEME == "light" else "#00D4FF", 0.5)
        c.saveState()
        # 3D gyroscope rings (tilted ellipses) behind the photo
        self._ring(c, cx, cy, b * 0.475, b * 0.295, -24, violet, 1.1, dash=(4, 3),
                   sats=((b * 0.475, 0, 2.3), (-b * 0.30, b * 0.235, 1.7)))
        self._ring(c, cx, cy, b * 0.44, b * 0.255, 18, mint, 1.0, dash=(1.4, 3),
                   sats=((b * 0.20, -b * 0.165, 1.8),))
        self._ring(c, cx, cy, b * 0.49, b * 0.34, 38, cyan, 1.2,
                   sats=((-b * 0.49, 0, 2.0), (0, b * 0.34, 1.6)))
        # photo (rounded, clipped)
        c.saveState()
        c.setFillColor(colors.white)
        c.roundRect(x0, y0, s, s, r, stroke=0, fill=1)
        p = c.beginPath()
        p.roundRect(x0, y0, s, s, r)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(self.img_path, x0, y0, s, s, preserveAspectRatio=True, anchor="c", mask="auto")
        # bottom tag band: dark gradient strip + tagline (torso area only, face stays clear)
        c.setFillColor(_ac("#05070F", 0.62))
        c.rect(x0, y0, s, 15, stroke=0, fill=1)
        c.setFillColor(_ac("#7B5CFF", 0.85))
        c.rect(x0, y0 + 15, s, 1.1, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(FONT_B, 4.3)
        c.drawCentredString(cx, y0 + 8.8, "TRACE THE DARK WEB.")
        c.setFillColor(_ac("#00FFC8" if THEME == "dark" else "#00B894", 1.0))
        c.setFont(FONT_B, 4.1)
        c.drawCentredString(cx, y0 + 2.8, "BREACH TO DEFEND.")
        c.restoreState()
        # frame + HUD corner brackets
        c.setLineWidth(1.2)
        c.setStrokeColor(_ac("#7B5CFF", 0.9))
        c.roundRect(x0, y0, s, s, r, stroke=1, fill=0)
        c.setLineWidth(1.7)
        c.setStrokeColor(_ac("#00B894" if THEME == "light" else "#00FFC8", 0.9))
        L, off = 10, 3.5
        for sx, sy, dx, dy in [(x0, y0 + s, 1, 1), (x0 + s, y0 + s, -1, 1),
                               (x0, y0, 1, -1), (x0 + s, y0, -1, -1)]:
            c.line(sx + dx * off, sy + dy * off, sx + dx * off + dx * L, sy + dy * off)
            c.line(sx + dx * off, sy + dy * off, sx + dx * off, sy + dy * off + dy * L)
        # targeting reticle (top-right corner inside the photo frame, clear of top pill)
        rcx, rcy = x0 + s - 7.5, y0 + s - 7.5
        c.saveState()
        c.translate(rcx, rcy)
        c.setStrokeColor(_ac("#7B5CFF", 0.8)); c.setLineWidth(0.85); c.setDash(2.2, 1.8)
        c.circle(0, 0, 6.2, stroke=1, fill=0)
        c.setStrokeColor(_ac("#00B894" if THEME == "light" else "#00FFC8", 0.85)); c.setDash(1, 2.0)
        c.circle(0, 0, 3.8, stroke=1, fill=0)
        c.setDash()
        c.setStrokeColor(_ac("#00B894" if THEME == "light" else "#00FFC8", 1.0)); c.setLineWidth(1.0)
        c.line(0, 6.2, 0, 8.8); c.line(0, -8.8, 0, -6.2); c.line(-8.8, 0, -6.2, 0); c.line(6.2, 0, 8.8, 0)
        c.restoreState()
        # non-overlapping HUD badges (top & bottom of photo, strictly within box height)
        def badge(txt, bx, by, fg, fs=3.8, h=8.5):
            c.setFont(FONT_B, fs)
            tw = stringWidth(txt, FONT_B, fs)
            c.setFillColor(_ac("#0B1226", 0.94))
            c.roundRect(bx, by, tw + 7, h, 2.6, stroke=0, fill=1)
            c.setFillColor(fg)
            c.drawString(bx + 3.5, by + 2.7, txt)
            return tw + 7
        badge("● TOR_OSINT // DARK_WEB", 2, y0 + s + 3.5,
              _ac("#00FFC8" if THEME == "dark" else "#5EEAD4", 1.0), fs=3.7)
        id_txt = "ID · RKP_CEH_v12"
        id_w = stringWidth(id_txt, FONT_B, 3.7) + 7
        badge(id_txt, max(2, (b - id_w) / 2.0), max(0.5, y0 - 10.5), _ac("#FFFFFF", 1.0), fs=3.7)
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
           "authorized VAPT, OWASP Web/API security, red-team adversary emulation, vulnerability assessment and "
           "dark-web threat intelligence. Creator of RatanSec OS, Ratan OS v1.3.1, Super Agent v2.2.0 "
           "(139 tools + Android APK), Operation VAJRA v2.6.0 (44 tools) and RATAN CLI v2.3.0; 500+ trained.")

STATS = [("10+ Years", "Security & Training (6+ front-line)"),
         ("500+", "Professionals & students trained"),
         ("139 Tools", "Integrated in RatanSec AI Agent"),
         ("7 Repos", "Security OS, agents & labs")]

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
             "Engineered RatanSec OS and Super Agent v2.2.0 (139 tools, /api/capabilities, HTML/SARIF reports, Android v2.2.0 APK) with strict scope allow-lists, RoE ledger and approval gates; authored Operation VAJRA v2.6.0 (44 tools incl. Dark Web OSINT, --bundle ZIP).",
             "Authoring AI/LLM red-teaming curricula covering prompt injection, jailbreak testing, and agentic tool containment alongside OWASP, Metasploit, and Burp Suite labs.",
             "Training 500+ students and professionals through intensive workshops and practical Capture The Flag (CTF) simulations.",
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
    ("Scanners / OS", "Nessus · OWASP ZAP · Kali Linux · Parrot OS · RATAN OS"),
    ("Virtual Labs", "VAPT Lab · Exploit Lab · OWASP API Lab · Wireless Lab · CTF Arena · Linux Lab"),
]

PUBS = [
    ("Cybersecurity & Ethical Hacking Course Handbook",
     "CMU MSIS-modelled offensive/defensive guide covering cryptography, PKI, Kerberos, OAuth 2.0, "
     "Federated SSO & AI/LLM Red Teaming bootcamps."),
]

PROJECTS = [
    ("Ratan OS v1.3.1 & Cloud VM", "Open-Source Distro · vmctl v2.1.0",
     "Debian/Kali live ISOs & cloud VMs (ratan-audit --html/--sarif, vmctl SHA-256 downloader).",
     "github.com/Ratan-patel/ratan-os"),
    ("Super Agent v2.2 & VAJRA v2.6", "Agentic AI · 139 + 44 Tools",
     "RoE-enforced console (HTML/SARIF, Android v2.2 APK) + VAJRA v2.6 (Dark Web OSINT, ZIP).",
     "github.com/Ratan-patel/Ratan-patel.github.io"),
    ("AI Agents, Lab & Downloads", "52 + 24 Tools · RATAN CLI v2.3",
     "free-super-agent-ratan (52), agent-starter (24), RATAN v2.3 & unified GitHub downloads.",
     "ratan-patel.github.io/downloads.html"),
]


# ----------------------------------------------------------------------------- build
def build():
    global _TMP_DIR
    with tempfile.TemporaryDirectory() as _tmp:
        _TMP_DIR = _tmp
        _build_inner(_tmp)
    _TMP_DIR = None


def _build_inner(tmp_dir):
    # crisp bust portrait with outer green/black border edges cleanly cropped off
    from PIL import Image as PILImage
    im = PILImage.open(PHOTO).convert("RGB")
    im = im.crop((44, 24, 1180, 1160)).resize((1000, 1000), PILImage.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=95, optimize=True)
    photo_path = os.path.join(tmp_dir, "_photo_small.jpg")
    with open(photo_path, "wb") as f:
        f.write(buf.getvalue())

    doc = BaseDocTemplate(OUT_PDF, pagesize=A4, leftMargin=M_L, rightMargin=M_R, topMargin=M_T,
                          bottomMargin=M_B, title="Ratan Kumar Patel — CEH v12 | AI Red Team Lead | Dark Web Researcher",
                          author="Ratan Kumar Patel",
                          subject="Cybersecurity Practitioner · AI Red Team Lead & Ethical Hacking Trainer · Dark Web Analyst & Researcher")
    frame = Frame(M_L, M_B, CONTENT_W, PAGE_H - M_T - M_B, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0, id="main")
    def on_page(c, doc_):
        c.saveState()
        if PAGE_BG:
            c.setFillColor(colors.HexColor(PAGE_BG))
            c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        c.setFillColor(LINE)
        c.rect(0, PAGE_H - 5, PAGE_W, 5, stroke=0, fill=1)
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
        PM(icon("⌂") + "South Extension, New Delhi &nbsp; " + icon("☎") + "+91 8700914564 &nbsp; "
           + icon("✈") + "Indian Passport (Valid 2029)", S_CONTACT),
        PM(icon("✉") + "patelratan460@gmail.com &nbsp; " + icon("♁") +
           "ratan-patel.github.io · github.com/Ratan-patel &nbsp; English, Hindi", S_CONTACT),
    ]

    def badge(text, style, width, bg, border=None):
        b = Table([[P(text, style)]], colWidths=[width], rowHeights=[13.5])
        ts = [("BACKGROUND", (0, 0), (-1, -1), bg),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
              ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
              ("ROUNDEDCORNERS", [3, 3, 3, 3])]
        if border is not None:
            ts.append(("BOX", (0, 0), (-1, -1), 0.8, border))
        b.setStyle(TableStyle(ts))
        return b

    def _qr_verify(url, box_sz=34):
        qrw = qr.QrCodeWidget(url, barFillColor=INK, barBorder=0)
        b = qrw.getBounds()
        bw, bh = b[2] - b[0], b[3] - b[1]
        d = Drawing(box_sz, box_sz, transform=[box_sz / bw, 0, 0, box_sz / bh, -b[0] * box_sz / bw, -b[1] * box_sz / bh])
        d.add(qrw)
        d.hAlign = "CENTER"
        return d

    qr_cap = st("qr_cap", fontName=FONT_B, fontSize=5.2, leading=6.4, textColor=GREEN, alignment=TA_CENTER)
    qr_box = Table([[_qr_verify("https://ratan-patel.github.io/cv.html", 34)],
                    [P("SCAN · VERIFY LIVE CV", qr_cap)]], colWidths=[90])
    qr_box.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    badge_cell = [badge("READY TO JOIN", S_BADGE_DARK, 90, BADGE_BG, LINE), Spacer(1, 2.5),
                  badge("CEH V12 · ECC92840", S_BADGE_LIGHT, 90, GREEN_BOX_BG, GREEN_BOX_BORDER), Spacer(1, 2.5),
                  qr_box]
    badges = Table([[badge_cell]], colWidths=[92])
    badges.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    badges.hAlign = "RIGHT"

    photo = HoloPhoto(photo_path, box=88, photo=62)
    header = Table([[photo, name_cell, badges]],
                   colWidths=[94, CONTENT_W - 94 - 94, 94])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 10),
        ("RIGHTPADDING", (1, 0), (2, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    pr_hdr = Probe()
    story += [header, pr_hdr, Spacer(1, 5), HRFlowable(width="100%", thickness=1.0, color=LINE, spaceAfter=5)]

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
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
    ]))
    pr_strip = Probe()
    if STRIP:
        story += [strip, pr_strip, Spacer(1, 5)]

    # ---- DARK WEB highlight box (green tint, full width)
    dw_inner = [
        DashHeading(DARK_WEB_HEAD, size=9.8, rule=False, gap=2, color=BAND_HEAD, dash_color=MINT, grad=("#6D28D9", "#1D4ED8")),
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
    story += [dw, pr_dw, Spacer(1, 4)]

    # ---- left column: summary, experience, publications
    left = [DashHeading("Professional Summary"), Spacer(1, 3), PM(summary_markup(), S_BODY), Spacer(1, 3.5),
            DashHeading("Professional Experience"), Spacer(1, 3)]
    for i, r in enumerate(ROLES):
        left += role(r["title"], r["org"], r["date"], r["bullets"], LEFT_W)
        left.append(Spacer(1, 3 if i < len(ROLES) - 1 else 3.5))
    pubs = []
    for t, d in PUBS:
        pubs += [P(t, S_BOX_T), Spacer(1, 1.5), P(d, S_BOX)]
    if not PUBS_PANEL:
        left += [DashHeading("Publications & Courses"), Spacer(1, 4)]
        left.append(box(pubs, LEFT_W, pad=7))
    pr_left = Probe()
    left.append(pr_left)

    # ---- right panel (grey bordered): education, certifications, skills, tools
    rp = [DashHeading("Education", size=9.2, gap=1.6), Spacer(1, 2.5)]
    for i, (t, s_) in enumerate(EDU):
        rp += [P(t, S_BOX_T), P(s_, S_BOX)]
        if i < len(EDU) - 1:
            rp.append(Spacer(1, 2.5))
    rp.append(Spacer(1, 3.5))

    rp += [DashHeading("Certifications & Verification", size=7.2, gap=1.6), Spacer(1, 2.5),
           P("CEH v12 — EC-Council", S_BOX_T),
           P("ID: ECC92840 · Valid Jul 2024 – Jul 2027", S_BOX),
           Spacer(1, 1.5),
           PM('<b><font color="%s">Bug Bounty:</font></b> Synack · Bugcrowd · HackerOne' % hx(KW), S_BOX),
           Spacer(1, 1.5),
           PM('<b><font color="%s">Legal Posture:</font></b> Ethical &amp; Authorised (IT Act)' % hx(TITLE_DW), S_BOX),
           Spacer(1, 3.5)]

    rp += [DashHeading("Core Skills", size=9.2, gap=1.6), Spacer(1, 2.5), Chips(SKILL_CHIPS, font_size=knob("CHIPS", 6.5)), Spacer(1, 4)]

    rp += [DashHeading("Security Tools & Labs", size=9.2, gap=1.6), Spacer(1, 2.5)]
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
        rp += [Spacer(1, 3.5), DashHeading("Publications & Courses", size=9.2, gap=1.6), Spacer(1, 2.5)]
        rp.append(box(pubs, PANEL_IN, bg=WHITE_BOX, border=PANEL_BORDER, pad=5.5))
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
    story += [cols, pr_cols, Spacer(1, 3.5),
              DashHeading("Selected Open-Source & Security Projects (GitHub)"), Spacer(1, 4),
              proj, Spacer(1, 4)]

    # ---- footer
    foot = Table([[P("100% Legal & Authorised Testing (IT Act 2000/2008) | Verify ID: ECC92840 | Downloads: ratan-patel.github.io/downloads.html", S_FOOT),
                   P("Page 1 of 1", S_FOOT_R)]], colWidths=[CONTENT_W - 48, 48])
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

    # ---- PNG (300 dpi, matches cv.html) & WebP preview
    try:
        import pymupdf
        d = pymupdf.open(OUT_PDF)
        pix = d[0].get_pixmap(dpi=300)
        pix.save(OUT_PNG)
        PILImage.open(OUT_PNG).convert("RGB").save(OUT_WEBP, format="WEBP", quality=90, method=6)
        print("pages:", d.page_count)
    except Exception as e:  # pragma: no cover
        print("png preview skipped:", e)
    print("written:", OUT_PDF, os.path.getsize(OUT_PDF), "bytes")
    print("written:", OUT_PNG, os.path.getsize(OUT_PNG), "bytes")
    if os.path.exists(OUT_WEBP):
        print("written:", OUT_WEBP, os.path.getsize(OUT_WEBP), "bytes")


if __name__ == "__main__":
    build()
