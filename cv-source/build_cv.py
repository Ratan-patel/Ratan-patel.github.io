#!/usr/bin/env python3
"""
Build the research-grade, Ethical-Hacking-first 1-page A4 CV of Ratan Kumar Patel:
  - ratan_patel_cv.pdf  (infinite-res vector A4, real clickable hyperlinks, ATS-clean text order)
  - ratan_patel_cv.png  (600 DPI ultra-high-resolution, 4961x7016 px)
  - ratan_patel_cv.webp (300 DPI fast web preview)

Key design features:
  - Dark obsidian executive header banner with pure-vector 3D isometric cyber-hex mesh & nodes
  - 3D gyroscope vector orbital portrait frame (clean face crop, zero text over portrait)
  - Ethical Hacking, VAPT & AI/LLM Red Teaming prioritized right at the top
  - Vector 4-stage Offensive & AI Red-Team Research Pipeline (3D isometric nodes)
  - Vector 6-axis Capability Radar Chart (pure crisp PDF paths)
  - Short, corporate-safe Threat Intelligence & Dark-Web OSINT section placed lower in the page
  - Real clickable links on Email, LinkedIn, Portfolio, GitHub, Projects, Downloads & QR Code
  - Scannable vector QR code + CEH v12 verification ID + Authorized IT Act compliance posture

Run: python3 cv-source/build_cv.py
"""
from __future__ import annotations

import io
import math
import os
import sys
import tempfile

from PIL import Image as PILImage
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdf_canvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PDF = os.path.join(ROOT, "ratan_patel_cv.pdf")
OUT_PNG = os.path.join(ROOT, "ratan_patel_cv.png")
OUT_WEBP = os.path.join(ROOT, "ratan_patel_cv.webp")
PHOTO = os.path.join(ROOT, "assets", "ratan_enhanced_photo.png")

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
pdfmetrics.registerFont(TTFont("DJ", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DJ-B", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DJS-B", os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")))
pdfmetrics.registerFontFamily("DJ", normal="DJ", bold="DJ-B", italic="DJ", boldItalic="DJ-B")

PAGE_W, PAGE_H = A4  # 595.28 x 841.89 pt

# Research-lab palette: Deep Obsidian Banner + Crisp White Print Body
C_DARK_BG = colors.HexColor("#06101E")
C_DARK_BG2 = colors.HexColor("#0B2036")
C_MINT = colors.HexColor("#10B981")
C_MINT_BRT = colors.HexColor("#34D399")
C_CYAN = colors.HexColor("#0284C7")
C_CYAN_BRT = colors.HexColor("#38BDF8")
C_INDIGO = colors.HexColor("#4F46E5")
C_VIOLET_SOFT = colors.HexColor("#6366F1")
C_DARK_TEXT = colors.HexColor("#0B1220")
C_BODY = colors.HexColor("#1E293B")
C_MUTED = colors.HexColor("#475569")
C_FAINT = colors.HexColor("#64748B")
C_LINE = colors.HexColor("#CBD5E1")
C_LINE_SOFT = colors.HexColor("#E2E8F0")
C_PANEL = colors.HexColor("#F1F5F9")
C_CARD = colors.HexColor("#F8FAFC")
C_WHITE = colors.white
C_TEAL_DARK = colors.HexColor("#0F766E")
C_EMERALD_DARK = colors.HexColor("#047857")
C_SLATE_BADGE = colors.HexColor("#0F2942")


def _rgba(hex_code: str, alpha: float) -> colors.Color:
    h = hex_code.lstrip("#")
    return colors.Color(int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, alpha=alpha)


def draw_3d_banner_mesh(c: pdf_canvas.Canvas, x0: float, y0: float, w: float, h: float) -> None:
    """Pure-vector deep-navy executive header with isometric 3D cyber-hex wireframe & nodes."""
    c.saveState()
    p = c.beginPath()
    p.rect(x0, y0, w, h)
    c.clipPath(p, stroke=0, fill=0)

    # Diagonal layered gradient strips (smooth print-safe vector gradient)
    steps = 48
    for i in range(steps):
        t = i / float(steps - 1)
        r = (6 + (13 - 6) * t) / 255.0
        g = (16 + (34 - 16) * t) / 255.0
        b = (30 + (56 - 30) * t) / 255.0
        c.setFillColorRGB(r, g, b)
        sx = x0 + (w / steps) * i
        c.rect(sx, y0, (w / steps) + 1.0, h, stroke=0, fill=1)

    # Soft radial-style glowing vector halos (concentric translucent circles)
    for rad, col, al in [
        (170, "#0EA5E9", 0.045), (125, "#0EA5E9", 0.055), (85, "#10B981", 0.065),
    ]:
        c.setFillColor(_rgba(col, al))
        c.circle(x0 + 82, y0 + h * 0.52, rad, stroke=0, fill=1)
    for rad, col, al in [
        (150, "#10B981", 0.04), (95, "#6366F1", 0.045),
    ]:
        c.setFillColor(_rgba(col, al))
        c.circle(x0 + w - 60, y0 + h * 0.35, rad, stroke=0, fill=1)

    # 3D perspective floor grid (subtle cyber horizon lines)
    c.setLineWidth(0.35)
    c.setStrokeColor(_rgba("#38BDF8", 0.14))
    vp_x, vp_y = x0 + w * 0.56, y0 + h + 65
    for i in range(-8, 14):
        bx = x0 + i * 38
        c.line(bx, y0, vp_x + (bx - vp_x) * 0.35, y0 + h)
    for row in range(1, 6):
        ry = y0 + (row ** 1.32) * 14
        if ry < y0 + h:
            c.setStrokeColor(_rgba("#10B981", 0.08 + row * 0.015))
            c.line(x0, ry, x0 + w, ry)

    # Isometric 3D wireframe cubes (floating research nodes on right-center background)
    def iso_cube(cx: float, cy: float, s: float, stroke_hex: str, al: float) -> None:
        c.saveState()
        c.setLineWidth(0.6)
        c.setStrokeColor(_rgba(stroke_hex, al))
        ang = [math.radians(a) for a in (90, 150, 210, 270, 330, 30)]
        pts = [(cx + s * math.cos(a), cy + s * math.sin(a)) for a in ang]
        p_hex = c.beginPath()
        p_hex.moveTo(*pts[0])
        for pt in pts[1:]:
            p_hex.lineTo(*pt)
        p_hex.close()
        c.drawPath(p_hex, stroke=1, fill=0)
        # internal 3D edges to center
        for idx in (1, 3, 5):
            c.line(cx, cy, pts[idx][0], pts[idx][1])
        # subtle top face fill
        pf = c.beginPath()
        pf.moveTo(cx, cy)
        pf.lineTo(*pts[5])
        pf.lineTo(*pts[0])
        pf.lineTo(*pts[1])
        pf.close()
        c.setFillColor(_rgba(stroke_hex, al * 0.25))
        c.drawPath(pf, stroke=0, fill=1)
        c.restoreState()

    iso_cube(x0 + 382, y0 + 26, 15, "#38BDF8", 0.22)
    iso_cube(x0 + 422, y0 + 88, 11, "#34D399", 0.24)
    iso_cube(x0 + 462, y0 + 20, 9, "#818CF8", 0.20)
    iso_cube(x0 + 340, y0 + 98, 7, "#34D399", 0.16)

    # Neural mesh constellation edges
    nodes = [
        (x0 + 328, y0 + 96), (x0 + 372, y0 + 28), (x0 + 408, y0 + 86),
        (x0 + 455, y0 + 20), (x0 + 478, y0 + 98), (x0 + 292, y0 + 18),
    ]
    c.setLineWidth(0.45)
    c.setStrokeColor(_rgba("#34D399", 0.22))
    for i, j in [(0, 2), (0, 1), (1, 2), (1, 3), (2, 3), (2, 4), (5, 1)]:
        c.line(nodes[i][0], nodes[i][1], nodes[j][0], nodes[j][1])
    for nx, ny in nodes:
        c.setFillColor(_rgba("#38BDF8", 0.45))
        c.circle(nx, ny, 1.8, stroke=0, fill=1)

    # Crisp emerald-cyan bottom accent bar
    bar_steps = 40
    for i in range(bar_steps):
        t = i / float(bar_steps - 1)
        c.setFillColorRGB(
            (16 + (56 - 16) * t) / 255.0,
            (185 + (189 - 185) * t) / 255.0,
            (129 + (248 - 129) * t) / 255.0,
        )
        c.rect(x0 + (w / bar_steps) * i, y0, (w / bar_steps) + 0.6, 2.8, stroke=0, fill=1)
    c.restoreState()


def draw_3d_holo_portrait(c: pdf_canvas.Canvas, img_path: str, cx: float, cy: float, size: float = 64.0) -> None:
    """Clean professional bust portrait inside vector 3D gyroscope rings (NO text over face/chest)."""
    c.saveState()
    # 3D orbital rings behind/around portrait
    rings = [
        (size * 0.72, size * 0.40, -22, "#38BDF8", 0.55, 0.9, (3.5, 2.5), [(size * 0.72, 0, 2.1), (-size * 0.48, size * 0.30, 1.5)]),
        (size * 0.66, size * 0.34, 24, "#34D399", 0.65, 1.0, None, [(size * 0.40, -size * 0.27, 1.8), (-size * 0.66, 0, 1.6)]),
        (size * 0.76, size * 0.47, 46, "#818CF8", 0.40, 0.75, (1.5, 2.5), [(0, size * 0.47, 1.4)]),
    ]
    for rx, ry, rot, col_hex, alpha, lw, dash, sats in rings:
        c.saveState()
        c.translate(cx, cy)
        c.rotate(rot)
        c.setStrokeColor(_rgba(col_hex, alpha))
        c.setLineWidth(lw)
        if dash:
            c.setDash(dash[0], dash[1])
        c.ellipse(-rx, -ry, rx, ry, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(_rgba(col_hex, 0.95))
        for sx, sy, sr in sats:
            c.circle(sx, sy, sr, stroke=0, fill=1)
        c.restoreState()

    # Crisp circular/rounded-hex frame
    r = size / 2.0
    c.saveState()
    p = c.beginPath()
    p.circle(cx, cy, r)
    c.setFillColor(colors.HexColor("#0E2238"))
    c.drawPath(p, stroke=0, fill=1)
    c.clipPath(p, stroke=0, fill=0)
    c.drawImage(img_path, cx - r, cy - r, size, size, preserveAspectRatio=True, anchor="c", mask="auto")
    c.restoreState()

    # Glowing double rim + targeting ticks
    c.setLineWidth(1.6)
    c.setStrokeColor(_rgba("#34D399", 0.95))
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.setLineWidth(0.55)
    c.setStrokeColor(_rgba("#38BDF8", 0.65))
    c.circle(cx, cy, r + 3.0, stroke=1, fill=0)
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        c.setStrokeColor(_rgba("#34D399", 0.9))
        c.setLineWidth(1.2)
        c.line(cx + (r + 1.5) * math.cos(rad), cy + (r + 1.5) * math.sin(rad),
               cx + (r + 6.0) * math.cos(rad), cy + (r + 6.0) * math.sin(rad))
    c.restoreState()


def draw_qr(c: pdf_canvas.Canvas, url: str, x: float, y: float, sz: float, fg=C_DARK_TEXT, bg=C_WHITE) -> None:
    """Crisp vector QR code framed cleanly on white card with clickable PDF link."""
    c.saveState()
    c.setFillColor(bg)
    c.setStrokeColor(_rgba("#34D399", 0.85))
    c.setLineWidth(0.9)
    c.roundRect(x - 3, y - 3, sz + 6, sz + 6, 3, stroke=1, fill=1)
    qrw = qr.QrCodeWidget(url, barFillColor=fg, barBorder=0)
    b = qrw.getBounds()
    bw, bh = b[2] - b[0], b[3] - b[1]
    d = Drawing(sz, sz, transform=[sz / bw, 0, 0, sz / bh, -b[0] * sz / bw, -b[1] * sz / bh])
    d.add(qrw)
    d.drawOn(c, x, y)
    c.restoreState()
    c.linkURL(url, (x - 3, y - 3, x + sz + 3, y + sz + 3), relative=0)


def draw_section_heading(c: pdf_canvas.Canvas, x: float, y: float, w: float, text: str, accent=C_TEAL_DARK) -> float:
    """Crisp vector section heading with geometric diamond glyph + hairline rule."""
    c.saveState()
    # Isometric mini diamond icon
    dy = y + 3.0
    p = c.beginPath()
    p.moveTo(x, dy)
    p.lineTo(x + 3.2, dy + 3.2)
    p.lineTo(x + 6.4, dy)
    p.lineTo(x + 3.2, dy - 3.2)
    p.close()
    c.setFillColor(accent)
    c.drawPath(p, stroke=0, fill=1)

    c.setFillColor(C_DARK_TEXT)
    c.setFont("DJ-B", 8.8)
    c.drawString(x + 10.5, y, text.upper())
    c.setStrokeColor(accent)
    c.setLineWidth(1.2)
    tw = stringWidth(text.upper(), "DJ-B", 8.8)
    c.line(x, y - 3.2, x + min(w, tw + 24), y - 3.2)
    c.setStrokeColor(C_LINE)
    c.setLineWidth(0.55)
    c.line(x + min(w, tw + 24), y - 3.2, x + w, y - 3.2)
    c.restoreState()
    return y - 13.0


def wrap_text(text: str, font: str, size: float, max_w: float) -> list[str]:
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if not cur or stringWidth(cand, font, size) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(c: pdf_canvas.Canvas, x: float, y: float, text: str, font: str, size: float,
                 leading: float, max_w: float, color=C_BODY) -> float:
    c.setFont(font, size)
    c.setFillColor(color)
    for ln in wrap_text(text, font, size, max_w):
        c.drawString(x, y, ln)
        y -= leading
    return y


def draw_pipeline_strip(c: pdf_canvas.Canvas, x: float, y_top: float, w: float, h: float = 34.0) -> float:
    """3D extruded isometric 4-stage Offensive Security & AI Red-Team Research Pipeline."""
    y0 = y_top - h
    c.saveState()
    stages = [
        ("01", "RECON & ENUM", "Nmap · Subfinder · API", "#0F766E"),
        ("02", "VAPT & EXPLOIT", "Burp · Metasploit · OWASP", "#0369A1"),
        ("03", "AI / LLM RED TEAM", "Prompt Injection · Agents", "#4F46E5"),
        ("04", "SARIF & AUDIT", "RoE Gates · Evidence ZIP", "#047857"),
    ]
    gap = 9.0
    bw = (w - gap * 3) / 4.0
    ext = 2.6  # subtle 3D isometric drop extrusion
    for idx, (num, title, sub, col_hex) in enumerate(stages):
        bx = x + idx * (bw + gap)
        # 3D shadow / extrusion block
        c.setFillColor(_rgba("#0B1220", 0.14))
        c.roundRect(bx + ext, y0 - ext, bw, h, 4, stroke=0, fill=1)
        # main card
        c.setFillColor(C_WHITE)
        c.setStrokeColor(colors.HexColor(col_hex))
        c.setLineWidth(0.85)
        c.roundRect(bx, y0, bw, h, 4, stroke=1, fill=1)
        # left accent stripe
        c.setFillColor(colors.HexColor(col_hex))
        c.roundRect(bx, y0, 4.0, h, 2, stroke=0, fill=1)
        # stage number badge
        c.setFillColor(_rgba(col_hex, 0.12))
        c.roundRect(bx + 8, y0 + h - 14.5, 16, 10.5, 2, stroke=0, fill=1)
        c.setFillColor(colors.HexColor(col_hex))
        c.setFont("DJ-B", 6.2)
        c.drawCentredString(bx + 16, y0 + h - 11.4, num)
        # text
        c.setFillColor(C_DARK_TEXT)
        c.setFont("DJ-B", 6.9)
        c.drawString(bx + 27, y0 + h - 11.6, title)
        c.setFillColor(C_MUTED)
        c.setFont("DJ", 5.95)
        c.drawString(bx + 8.5, y0 + 8.2, sub)
        # connector arrow
        if idx < 3:
            ax = bx + bw + 1.2
            ay = y0 + h / 2.0
            c.setStrokeColor(C_TEAL_DARK)
            c.setLineWidth(1.0)
            c.line(ax, ay, ax + gap - 3.6, ay)
            pa = c.beginPath()
            pa.moveTo(ax + gap - 4.2, ay + 2.4)
            pa.lineTo(ax + gap - 1.2, ay)
            pa.lineTo(ax + gap - 4.2, ay - 2.4)
            pa.close()
            c.setFillColor(C_TEAL_DARK)
            c.drawPath(pa, stroke=0, fill=1)
    c.restoreState()
    return y0 - 13.0


def draw_radar_chart(c: pdf_canvas.Canvas, cx: float, cy: float, radius: float) -> None:
    """Research-grade 6-axis hexagonal vector capability radar chart."""
    c.saveState()
    axes = [
        ("Ethical Hacking", 0.96),
        ("Web / API VAPT", 0.95),
        ("AI Red Team", 0.92),
        ("Tool Dev", 0.90),
        ("Training & CTF", 0.96),
        ("CTI / OSINT", 0.88),
    ]
    n = len(axes)
    angles = [math.radians(90 - i * (360.0 / n)) for i in range(n)]

    # Subtle 3D outer shadow ring
    c.setFillColor(_rgba("#0F766E", 0.04))
    c.circle(cx, cy, radius + 3.0, stroke=0, fill=1)

    # Concentric grid polygons
    for lvl in (0.33, 0.66, 1.0):
        pg = c.beginPath()
        for i, a in enumerate(angles):
            px, py = cx + radius * lvl * math.cos(a), cy + radius * lvl * math.sin(a)
            pg.moveTo(px, py) if i == 0 else pg.lineTo(px, py)
        pg.close()
        c.setStrokeColor(C_LINE if lvl == 1.0 else C_LINE_SOFT)
        c.setLineWidth(0.65 if lvl == 1.0 else 0.45)
        c.drawPath(pg, stroke=1, fill=0)

    # Axis spokes
    c.setStrokeColor(C_LINE_SOFT)
    c.setLineWidth(0.45)
    for a in angles:
        c.line(cx, cy, cx + radius * math.cos(a), cy + radius * math.sin(a))

    # Secondary baseline ring (offset cyan outline for subtle 3D depth)
    pd = c.beginPath()
    for i, ((_, val), a) in enumerate(zip(axes, angles)):
        px, py = cx + radius * (val - 0.04) * math.cos(a) + 1.0, cy + radius * (val - 0.04) * math.sin(a) - 1.0
        pd.moveTo(px, py) if i == 0 else pd.lineTo(px, py)
    pd.close()
    c.setFillColor(_rgba("#4F46E5", 0.14))
    c.drawPath(pd, stroke=0, fill=1)

    # Main proficiency polygon
    pm = c.beginPath()
    pts = []
    for i, ((_, val), a) in enumerate(zip(axes, angles)):
        px, py = cx + radius * val * math.cos(a), cy + radius * val * math.sin(a)
        pts.append((px, py))
        pm.moveTo(px, py) if i == 0 else pm.lineTo(px, py)
    pm.close()
    c.setFillColor(_rgba("#10B981", 0.25))
    c.setStrokeColor(C_TEAL_DARK)
    c.setLineWidth(1.2)
    c.drawPath(pm, stroke=1, fill=1)

    # Nodes + Labels
    c.setFont("DJ-B", 5.5)
    for (lbl, _), (px, py), a in zip(axes, pts, angles):
        c.setFillColor(C_EMERALD_DARK)
        c.circle(px, py, 2.0, stroke=0, fill=1)
        c.setFillColor(C_WHITE)
        c.circle(px, py, 0.75, stroke=0, fill=1)
        lx = cx + (radius + 9.5) * math.cos(a)
        ly = cy + (radius + 8.5) * math.sin(a) - 2.0
        c.setFillColor(C_DARK_TEXT)
        if abs(math.cos(a)) < 0.2:
            c.drawCentredString(lx, ly, lbl)
        elif math.cos(a) > 0:
            c.drawString(lx - 4, ly, lbl)
        else:
            c.drawRightString(lx + 4, ly, lbl)
    c.restoreState()


def draw_chips(c: pdf_canvas.Canvas, x: float, y_top: float, max_w: float,
               items: list[tuple[str, bool]]) -> float:
    """Wrap vector skill chips. Tuple: (label, is_highlight)."""
    fs, hp, vp, gap, lg = 6.1, 4.2, 2.2, 3.0, 3.0
    ch = fs + 2 * vp + 0.8
    cx, cy = x, y_top - ch
    c.saveState()
    c.setFont("DJ-B", fs)
    for text, hi in items:
        tw = stringWidth(text, "DJ-B", fs) + 2 * hp
        if cx > x and cx + tw > x + max_w:
            cx = x
            cy -= ch + lg
        c.setFillColor(_rgba("#0F766E", 0.11) if hi else C_WHITE)
        c.setStrokeColor(C_TEAL_DARK if hi else C_LINE)
        c.setLineWidth(0.65 if hi else 0.55)
        c.roundRect(cx, cy, tw, ch, 2.2, stroke=1, fill=1)
        c.setFillColor(C_EMERALD_DARK if hi else C_DARK_TEXT)
        c.drawString(cx + hp, cy + vp + 0.9, text)
        cx += tw + gap
    c.restoreState()
    return cy - 5.0


def build() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        # Crisp zoomed bust crop (removes outer green/black edges completely)
        im = PILImage.open(PHOTO).convert("RGB")
        im = im.crop((185, 85, 1005, 905)).resize((1200, 1200), PILImage.LANCZOS)
        photo_path = os.path.join(tmp, "portrait_hd.jpg")
        im.save(photo_path, format="JPEG", quality=96, optimize=True)

        c = pdf_canvas.Canvas(OUT_PDF, pagesize=A4)
        c.setTitle("Ratan Kumar Patel — Ethical Hacker, AI Red Team Lead & VAPT Engineer (CEH v12)")
        c.setAuthor("Ratan Kumar Patel")
        c.setSubject("Ethical Hacking · AI/LLM Red Teaming · VAPT · Offensive Security · Cybersecurity Training")
        c.setKeywords(
            "Ethical Hacker, CEH v12, AI Red Team, LLM Security, VAPT, Penetration Testing, OWASP Top 10, "
            "API Security, Burp Suite, Metasploit, Nmap, Nuclei, Python, Bash, TypeScript, Docker, FastAPI, "
            "MITRE ATT&CK, MITRE ATLAS, SARIF, Cybersecurity Trainer, CTF, Noida, Delhi NCR, Remote"
        )

        # ---- 1. FULL-WIDTH EXECUTIVE 3D VECTOR HEADER BANNER ----
        banner_h = 114.0
        banner_y = PAGE_H - banner_h
        draw_3d_banner_mesh(c, 0, banner_y, PAGE_W, banner_h)

        # ATS Reading Order: Name & Title drawn FIRST (before portrait frame graphics)
        tx = 120.0
        c.setFillColor(C_WHITE)
        c.setFont("DJS-B", 20.5)
        c.drawString(tx, PAGE_H - 34, "RATAN KUMAR PATEL")

        c.setFillColor(C_MINT_BRT)
        c.setFont("DJ-B", 9.0)
        c.drawString(tx, PAGE_H - 50, "Ethical Hacker  ·  AI Red Team Lead  ·  VAPT & Offensive Security Engineer")

        c.setFillColor(C_CYAN_BRT)
        c.setFont("DJ", 7.8)
        c.drawString(tx, PAGE_H - 63, "CEH v12 Certified  ·  Cybersecurity Trainer (500+ Trained)  ·  Security Tool Builder")

        # Crisp clickable contact grid (readable 7.3pt!)
        c.setFont("DJ", 7.0)
        col2_x = tx + 168
        rows_contact = [
            (PAGE_H - 80, "Noida Sec 16 / Delhi NCR · Open to Remote", None, "+91 8700914564", "tel:+918700914564"),
            (PAGE_H - 92, "patelratan460@gmail.com", "mailto:patelratan460@gmail.com",
             "linkedin.com/in/ratan-kumar-patel-032a43367", "https://www.linkedin.com/in/ratan-kumar-patel-032a43367/"),
            (PAGE_H - 104, "ratan-patel.github.io", "https://ratan-patel.github.io/",
             "github.com/Ratan-patel", "https://github.com/Ratan-patel"),
        ]
        for ry, left_txt, left_url, right_txt, right_url in rows_contact:
            c.setFillColor(colors.HexColor("#E2E8F0") if not left_url else colors.HexColor("#7DD3FC"))
            c.drawString(tx, ry, left_txt)
            if left_url:
                lw = stringWidth(left_txt, "DJ", 7.0)
                c.linkURL(left_url, (tx, ry - 1.5, tx + lw, ry + 7.5), relative=0)
            c.setFillColor(colors.HexColor("#7DD3FC") if right_url else colors.HexColor("#E2E8F0"))
            c.drawString(col2_x, ry, right_txt)
            if right_url:
                rw = stringWidth(right_txt, "DJ", 7.0)
                c.linkURL(right_url, (col2_x, ry - 1.5, col2_x + rw, ry + 7.5), relative=0)

        # Left 3D gyroscope portrait
        draw_3d_holo_portrait(c, photo_path, cx=60.0, cy=banner_y + banner_h / 2.0, size=62.0)

        # Right column: CEH Badge + Vector Scannable QR Code
        bx_r = PAGE_W - 86.0
        c.setFillColor(_rgba("#10B981", 0.22))
        c.setStrokeColor(C_MINT_BRT)
        c.setLineWidth(0.85)
        c.roundRect(bx_r - 12, PAGE_H - 29, 78, 15, 3, stroke=1, fill=1)
        c.setFillColor(C_MINT_BRT)
        c.setFont("DJ-B", 6.2)
        c.drawCentredString(bx_r + 27, PAGE_H - 23.8, "CEH V12 · ECC92840")

        draw_qr(c, "https://ratan-patel.github.io/cv.html", bx_r + 4, PAGE_H - 86, 46)
        c.setFillColor(colors.HexColor("#CBD5E1"))
        c.setFont("DJ-B", 5.2)
        c.drawCentredString(bx_r + 27, PAGE_H - 96.5, "SCAN · VERIFY LIVE CV")
        c.setFillColor(C_MINT_BRT)
        c.setFont("DJ", 4.8)
        c.drawCentredString(bx_r + 27, PAGE_H - 103.5, "AUTHORIZED · LEGAL")

        # ---- 2. KPI METRICS STRIP ----
        M_L = 24.0
        M_R = 24.0
        CW = PAGE_W - M_L - M_R
        y = banner_y - 10.0

        kpis = [
            ("10+ Years", "Security & Training (2014–Present)", C_EMERALD_DARK),
            ("500+", "Professionals & Students Trained", C_CYAN),
            ("139 + 44", "Tools: Super Agent & VAJRA", C_INDIGO),
            ("7 Public+", "Open-Source Repos, OS & APKs", C_TEAL_DARK),
        ]
        kw = CW / 4.0
        kh = 32.0
        ky = y - kh
        c.setFillColor(C_CARD)
        c.setStrokeColor(C_LINE)
        c.setLineWidth(0.6)
        c.roundRect(M_L, ky, CW, kh, 4, stroke=1, fill=1)
        for i, (num, cap, col) in enumerate(kpis):
            kx = M_L + i * kw
            if i > 0:
                c.setStrokeColor(C_LINE_SOFT)
                c.line(kx, ky + 5, kx, ky + kh - 5)
            c.setFillColor(col)
            c.setFont("DJ-B", 11.8)
            c.drawString(kx + 10, ky + 15.5, num)
            c.setFillColor(C_MUTED)
            c.setFont("DJ", 6.1)
            c.drawString(kx + 10, ky + 5.8, cap)
        y = ky - 8.0

        # ---- 3. 3D RESEARCH PIPELINE (ETHICAL HACKING & AI RED TEAM FIRST) ----
        y = draw_pipeline_strip(c, M_L, y, CW, h=33.0)

        # ---- 4. TWO-COLUMN MAIN BODY ----
        COL_GAP = 14.0
        RIGHT_W = 186.0
        LEFT_W = CW - RIGHT_W - COL_GAP
        RX = M_L + LEFT_W + COL_GAP
        col_top_y = y - 2.0

        # --- LEFT COLUMN ---
        ly = col_top_y
        ly = draw_section_heading(c, M_L, ly, LEFT_W, "Professional Summary", C_EMERALD_DARK)
        summary = (
            "EC-Council CEH v12-certified Ethical Hacker, AI Red Team Lead, and Cybersecurity Trainer "
            "with 10+ years in security & IT training (6+ years front-line) across authorized Web/API "
            "and network VAPT, OWASP Top 10, adversary emulation, and LLM/agentic red teaming. Builder "
            "of open-source offensive security platforms — RatanSec OS, Ratan OS v1.3.1, Super Agent "
            "v2.2.0 (139 tools + Android APK), Operation Vajra v2.6.0 (44 tools), and RATAN CLI v2.3.0 — "
            "with 500+ professionals trained through hands-on labs and CTF simulations."
        )
        ly = draw_wrapped(c, M_L, ly - 1, summary, "DJ", 7.8, 10.9, LEFT_W, C_BODY)
        ly -= 12.0

        ly = draw_section_heading(c, M_L, ly, LEFT_W, "Professional Experience", C_CYAN)
        roles = [
            (
                "Ethical Hacker & AI Red Team Lead",
                "Swastik Equator · New Delhi",
                "2024 – Present",
                [
                    "Conducting authorized Web/API, network, and cloud VAPT assessments; validating OWASP risks and delivering CVSS-prioritized remediation reports.",
                    "Architected RatanSec OS and Super Agent v2.2.0 (139 tools, /api/capabilities, HTML & SARIF 2.1.0 exports, Android v2.2.0 APK) with mandatory RoE ledger, scope allow-lists, and human-approval gates.",
                    "Authored Operation Vajra v2.6.0 (44 zero-dependency Termux/Linux tools, 5 OWASP/MITRE mission playbooks, --bundle ZIP archives) and RATAN CLI v2.3.0.",
                    "Designing AI/LLM red-teaming curricula covering prompt injection, jailbreak evaluation, and agentic tool containment; trained 500+ learners via workshops and CTF simulations.",
                ],
            ),
            (
                "Ethical Hacking Trainer & Security Consultant",
                "Appin Technology · New Delhi",
                "2020 – 2024",
                [
                    "Executed manual and automated vulnerability assessments and penetration testing across enterprise web applications, network perimeters, and firewalls.",
                    "Reviewed threat patterns and firewall policies; authored executive assessment reports with actionable risk-mitigation roadmaps and exploit validation.",
                    "Supported enterprise security operations through monitoring, vulnerability triage, and compliance audit documentation.",
                ],
            ),
            (
                "Ethical Hacking Trainer",
                "Cyber Huntez · Lucknow",
                "2014 – 2020",
                [
                    "Delivered hands-on ethical hacking instruction across network, web, and Linux exploitation using structured virtual lab exercises.",
                    "Built exploit-first practice labs and mentored aspiring practitioners in responsible vulnerability discovery and safe, authorized testing.",
                    "Developed practical courseware and guided learners through regional CTF challenges and applied capstone engagements.",
                ],
            ),
        ]
        for r_idx, (title, org, dates, bullets) in enumerate(roles):
            # Role title + pill
            c.setFillColor(C_DARK_TEXT)
            c.setFont("DJ-B", 9.0)
            c.drawString(M_L, ly, title)
            pw = 72.0
            c.setFillColor(_rgba("#0F766E", 0.10))
            c.setStrokeColor(C_TEAL_DARK)
            c.setLineWidth(0.55)
            c.roundRect(M_L + LEFT_W - pw, ly - 2.6, pw, 12.0, 3, stroke=1, fill=1)
            c.setFillColor(C_EMERALD_DARK)
            c.setFont("DJ-B", 6.5)
            c.drawCentredString(M_L + LEFT_W - pw / 2.0, ly + 1.0, dates)

            ly -= 10.6
            c.setFillColor(C_INDIGO)
            c.setFont("DJ-B", 7.6)
            c.drawString(M_L, ly, org)
            ly -= 10.0
            for b in bullets:
                c.setFillColor(C_MINT)
                c.setFont("DJ-B", 8.0)
                c.drawString(M_L + 1, ly, "›")
                ly = draw_wrapped(c, M_L + 9.0, ly, b, "DJ", 7.45, 10.1, LEFT_W - 10.0, C_BODY)
                ly -= 2.2
            ly -= 7.5 if r_idx < len(roles) - 1 else 9.5

        # Open-source security projects (PUBLIC VERIFIABLE REPOS ONLY, clickable!)
        ly = draw_section_heading(c, M_L, ly, LEFT_W, "Open-Source Security Research & Builds (GitHub)", C_INDIGO)
        projects = [
            (
                "Super Agent v2.2.0 & APK",
                "139 Tools · FastAPI · Kotlin",
                "RoE-enforced Kali AI copilot, HTML/SARIF exports, evidence ZIP & Android APK.",
                "github.com/Ratan-patel (Release)",
                "https://github.com/Ratan-patel/Ratan-patel.github.io/releases/tag/superagent-v2.2.0",
            ),
            (
                "Operation Vajra v2.6.0",
                "44 Tools · Zero-Dep Python",
                "Termux/Linux AI red-team agent, 5 OWASP/MITRE missions, --bundle ZIP & SARIF.",
                "ratan-patel.github.io/vajra.html",
                "https://ratan-patel.github.io/vajra.html",
            ),
            (
                "Ratan OS v1.3.1 & VM v2.1",
                "Debian ISOs · QEMU vmctl",
                "ratan-audit --html/--sarif hardening scorecard, SHA-256 downloader & 24-tool Starter.",
                "ratan-patel.github.io/downloads.html",
                "https://ratan-patel.github.io/downloads.html",
            ),
        ]
        pgap = 7.0
        pcw = (LEFT_W - pgap * 2) / 3.0
        pch = 65.0
        py = ly - pch
        for i, (pt, psub, pbody, plink, purl) in enumerate(projects):
            px = M_L + i * (pcw + pgap)
            # subtle 3D bottom shadow
            c.setFillColor(_rgba("#0B1220", 0.08))
            c.roundRect(px + 1.5, py - 1.5, pcw, pch, 3.5, stroke=0, fill=1)
            c.setFillColor(C_CARD)
            c.setStrokeColor(C_LINE)
            c.setLineWidth(0.7)
            c.roundRect(px, py, pcw, pch, 3.5, stroke=1, fill=1)
            # top bar
            c.setFillColor([C_EMERALD_DARK, C_INDIGO, C_CYAN][i])
            c.rect(px + 0.5, py + pch - 2.6, pcw - 1.0, 2.6, stroke=0, fill=1)

            c.setFillColor(C_DARK_TEXT)
            c.setFont("DJ-B", 6.85)
            c.drawString(px + 5.5, py + pch - 12.2, pt)
            c.setFillColor(C_TEAL_DARK)
            c.setFont("DJ-B", 5.8)
            c.drawString(px + 5.5, py + pch - 20.6, psub)
            draw_wrapped(c, px + 5.5, py + pch - 29.8, pbody, "DJ", 5.8, 7.6, pcw - 10.5, C_MUTED)
            c.setFillColor(colors.HexColor("#1D4ED8"))
            c.setFont("DJ-B", 4.75)
            c.drawString(px + 5.5, py + 6.0, plink)
            c.linkURL(purl, (px, py, px + pcw, py + pch), relative=0)
        ly = py - 11.0

        # ---- SHORT, CORPORATE-SAFE DARK-WEB / CTI BOX (LOWER POSITION!) ----
        cti_h = 38.0
        cti_y = ly - cti_h
        c.setFillColor(colors.HexColor("#F8FAFC"))
        c.setStrokeColor(C_LINE)
        c.setLineWidth(0.75)
        c.roundRect(M_L, cti_y, LEFT_W, cti_h, 3.5, stroke=1, fill=1)
        c.setFillColor(C_VIOLET_SOFT)
        c.roundRect(M_L, cti_y, 3.2, cti_h, 1.5, stroke=0, fill=1)
        c.setFillColor(C_INDIGO)
        c.setFont("DJ-B", 6.85)
        c.drawString(M_L + 9.0, cti_y + cti_h - 11.0, "THREAT INTELLIGENCE & DARK-WEB OSINT  (AUTHORIZED / SECONDARY SPECIALTY)")
        draw_wrapped(
            c, M_L + 9.0, cti_y + cti_h - 21.0,
            "Supporting red-team recon & breach-exposure monitoring within authorized scope: "
            "Tor · Ahmia · DeHashed · Have I Been Pwned · DeepDarkCTI · TorCrawl.py · PGP · MITRE ATT&CK.",
            "DJ", 6.4, 8.6, LEFT_W - 15.0, C_BODY
        )
        ly = cti_y - 8.0

        # ---- BOTTOM RESEARCH ASSURANCE STRIP (balances both columns evenly) ----
        qa_h = 18.0
        qa_y = max(39.0, ly - qa_h)
        c.setFillColor(_rgba("#06101E", 0.94))
        c.roundRect(M_L, qa_y, LEFT_W, qa_h, 3, stroke=0, fill=1)
        c.setFillColor(C_MINT_BRT)
        c.setFont("DJ-B", 5.55)
        c.drawCentredString(
            M_L + LEFT_W / 2.0, qa_y + 6.4,
            "SCOPE ALLOW-LISTS  ·  HUMAN APPROVAL GATES  ·  SHA-256 AUDIT CHAIN  ·  SARIF 2.1.0 EVIDENCE"
        )
        ly = qa_y - 4.0

        # --- RIGHT SIDEBAR ---
        ry_top = col_top_y + 2.0
        rp_bottom = 39.0
        c.setFillColor(C_PANEL)
        c.setStrokeColor(C_LINE)
        c.setLineWidth(0.75)
        c.roundRect(RX, rp_bottom, RIGHT_W, ry_top - rp_bottom, 5, stroke=1, fill=1)

        px = RX + 9.0
        pw_in = RIGHT_W - 18.0
        ry = ry_top - 12.0

        # Radar chart
        c.setFillColor(C_DARK_TEXT)
        c.setFont("DJ-B", 7.3)
        c.drawCentredString(RX + RIGHT_W / 2.0, ry, "OFFENSIVE CAPABILITY MATRIX")
        c.setStrokeColor(C_TEAL_DARK)
        c.setLineWidth(0.8)
        c.line(px + 20, ry - 3.0, px + pw_in - 20, ry - 3.0)
        draw_radar_chart(c, RX + RIGHT_W / 2.0, ry - 58.0, 38.0)
        ry -= 126.0

        # Core Skills (ATS-rich, Ethical Hacking & Engineering first!)
        ry = draw_section_heading(c, px, ry, pw_in, "Core Skills", C_EMERALD_DARK)
        skill_chips = [
            ("Ethical Hacking", True), ("VAPT", True), ("OWASP Top 10", True),
            ("AI / LLM Red Teaming", True), ("Prompt Injection", True),
            ("API Security", False), ("Red Teaming", False), ("Network Pentest", False),
            ("MITRE ATT&CK", False), ("MITRE ATLAS", False), ("SARIF 2.1.0", False),
            ("Agentic Security", False), ("Incident Response", False),
            ("CTF Design", False), ("CTI / OSINT", False),
        ]
        ry = draw_chips(c, px, ry + 2.0, pw_in, skill_chips)
        ry -= 6.5

        # 3-Column Technical Stack (replaces generic "Virtual Labs")
        ry = draw_section_heading(c, px, ry, pw_in, "Technical Stack", C_CYAN)
        stack_cols = [
            ("Offensive", ["Metasploit", "Burp Suite", "Nmap", "Nuclei", "SQLMap", "Wireshark", "Aircrack-ng"]),
            ("AppSec / OS", ["OWASP ZAP", "Nessus", "Kali Linux", "Parrot OS", "RatanSec OS", "Ratan OS"]),
            ("Engineering", ["Python", "Bash", "TypeScript", "FastAPI", "Docker", "QEMU / KVM", "Git"]),
        ]
        scw = pw_in / 3.0
        sh_top = ry + 1.5
        row_h = 8.9
        table_h = 12.0 + 7 * row_h + 2.0
        c.setFillColor(C_WHITE)
        c.setStrokeColor(C_LINE)
        c.setLineWidth(0.55)
        c.roundRect(px, sh_top - table_h, pw_in, table_h, 2.5, stroke=1, fill=1)
        c.setFillColor(_rgba("#0F766E", 0.08))
        c.rect(px + 0.5, sh_top - 11.5, pw_in - 1.0, 11.0, stroke=0, fill=1)
        for ci, (hdr, vals) in enumerate(stack_cols):
            cx_ = px + ci * scw
            if ci > 0:
                c.setStrokeColor(C_LINE_SOFT)
                c.setLineWidth(0.45)
                c.line(cx_, sh_top - table_h + 1, cx_, sh_top - 1)
            c.setFillColor(C_EMERALD_DARK)
            c.setFont("DJ-B", 5.95)
            c.drawString(cx_ + 3.5, sh_top - 8.2, hdr)
            c.setFillColor(C_BODY)
            c.setFont("DJ", 5.75)
            for ri, v in enumerate(vals):
                c.drawString(cx_ + 3.5, sh_top - 19.2 - ri * row_h, v)
        ry = sh_top - table_h - 11.0

        # Education
        ry = draw_section_heading(c, px, ry, pw_in, "Education", C_INDIGO)
        c.setFillColor(C_DARK_TEXT)
        c.setFont("DJ-B", 6.8)
        ry = draw_wrapped(c, px, ry + 1, "MS — Cybersecurity & Information Assurance", "DJ-B", 6.8, 8.6, pw_in, C_DARK_TEXT)
        ry = draw_wrapped(c, px, ry, "Western Governors University, USA · 2023", "DJ", 6.2, 8.0, pw_in, C_MUTED)
        ry -= 3.5
        ry = draw_wrapped(c, px, ry, "PG Diploma — Computer Applications", "DJ-B", 6.8, 8.6, pw_in, C_DARK_TEXT)
        ry = draw_wrapped(c, px, ry, "Board of Technical Education, U.P. · 2013", "DJ", 6.2, 8.0, pw_in, C_MUTED)
        ry -= 7.5

        # Certifications & Verification
        ry = draw_section_heading(c, px, ry, pw_in, "Certifications & Proof", C_EMERALD_DARK)
        ry = draw_wrapped(c, px, ry + 1, "CEH v12 — EC-Council", "DJ-B", 6.9, 8.8, pw_in, C_DARK_TEXT)
        ry = draw_wrapped(c, px, ry, "ID: ECC92840 · Valid Jul 2024 – Jul 2027", "DJ", 6.15, 8.0, pw_in, C_MUTED)
        ry -= 2.0
        ry = draw_wrapped(c, px, ry, "Bug Bounty: Synack · Bugcrowd · HackerOne", "DJ", 6.0, 8.0, pw_in, C_BODY)
        ry -= 2.0
        ry = draw_wrapped(c, px, ry, "Legal: Authorized Scope Only (IT Act 2000/2008)", "DJ-B", 5.8, 7.6, pw_in, C_TEAL_DARK)
        ry -= 7.5

        # Publications / Course Handbook (clickable!)
        ry = draw_section_heading(c, px, ry, pw_in, "Handbook & Lab", C_CYAN)
        pub_h = 46.0
        py_box = max(rp_bottom + 8.0, ry - pub_h + 2.0)
        c.setFillColor(C_WHITE)
        c.setStrokeColor(C_LINE)
        c.setLineWidth(0.55)
        c.roundRect(px, py_box, pw_in, ry - py_box + 2.0, 3, stroke=1, fill=1)
        draw_wrapped(c, px + 5.5, ry - 7.5, "Cybersecurity & Ethical Hacking Handbook", "DJ-B", 6.4, 8.0, pw_in - 10, C_DARK_TEXT)
        draw_wrapped(c, px + 5.5, ry - 21.5, "CMU MSIS-modeled cryptography, PKI, Kerberos, OAuth 2.0 & AI Red-Team guide.", "DJ", 5.8, 7.4, pw_in - 10, C_MUTED)
        c.setFillColor(colors.HexColor("#1D4ED8"))
        c.setFont("DJ-B", 5.7)
        c.drawString(px + 5.5, py_box + 5.0, "Interactive Lab: ratan-patel.github.io/lab/")
        c.linkURL("https://ratan-patel.github.io/lab/index.html", (px, py_box, px + pw_in, ry + 2), relative=0)

        # ---- 5. FOOTER (clickable!) ----
        c.setStrokeColor(C_LINE)
        c.setLineWidth(0.6)
        c.line(M_L, 26.0, PAGE_W - M_R, 26.0)
        c.setFillColor(C_MUTED)
        c.setFont("DJ", 6.2)
        c.drawString(M_L, 16.0, "100% Authorized & Ethical Security Testing (IT Act 2000/2008)  |  CEH ID: ECC92840  |  ")
        dl_x = M_L + stringWidth("100% Authorized & Ethical Security Testing (IT Act 2000/2008)  |  CEH ID: ECC92840  |  ", "DJ", 6.2)
        c.setFillColor(colors.HexColor("#1D4ED8"))
        c.setFont("DJ-B", 6.2)
        dl_lbl = "ratan-patel.github.io/downloads.html"
        c.drawString(dl_x, 16.0, dl_lbl)
        c.linkURL("https://ratan-patel.github.io/downloads.html", (dl_x, 14.0, dl_x + stringWidth(dl_lbl, "DJ-B", 6.2), 23.0), relative=0)

        c.setFillColor(C_MUTED)
        c.setFont("DJ", 6.2)
        c.drawRightString(PAGE_W - M_R, 16.0, "Page 1 of 1")

        c.save()
        print("left column bottom y:", round(ly, 1), "| sidebar bottom:", rp_bottom)
        print("sidebar cursor ry before handbook:", round(ry, 1), "| handbook box y:", round(py_box, 1))

    # ---- ULTRA-HIGH-RESOLUTION EXPORTS (600 DPI PNG + 300 DPI WebP preview) ----
    import pymupdf
    d = pymupdf.open(OUT_PDF)
    print("PDF pages:", d.page_count, "| Links:", len(d[0].get_links()))
    pix_hd = d[0].get_pixmap(dpi=600)
    pix_hd.save(OUT_PNG)
    pix_web = d[0].get_pixmap(dpi=250)
    PILImage.frombytes("RGB", [pix_web.width, pix_web.height], pix_web.samples).save(
        OUT_WEBP, format="WEBP", quality=92, method=6
    )
    print(f"PNG (600 DPI): {OUT_PNG} ({pix_hd.width}x{pix_hd.height} px, {os.path.getsize(OUT_PNG):,} bytes)")
    print(f"WebP (250 DPI): {OUT_WEBP} ({pix_web.width}x{pix_web.height} px, {os.path.getsize(OUT_WEBP):,} bytes)")
    print(f"PDF (Vector): {OUT_PDF} ({os.path.getsize(OUT_PDF):,} bytes)")


if __name__ == "__main__":
    build()
