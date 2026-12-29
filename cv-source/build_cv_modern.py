#!/usr/bin/env python3
"""Modern Executive-Cybersecurity 1-Page A4 Vector CV Generator for Ratan Kumar Patel.

Uses Playwright + local Chromium/Chrome + Pillow (zero ReportLab dependency).
Outputs:
  - ratan_patel_cv.pdf   (true vector A4 PDF, ATS-clean selectable text, real clickable links)
  - ratan_patel_cv.png   (crisp high-DPI raster preview, ~2382x3369 px @ 3x scale)
  - ratan_patel_cv.webp  (fast web-optimized preview for cv.html)

Usage:
  python3 cv-source/build_cv_modern.py
"""
from __future__ import annotations

import base64
import io
import math
import pathlib
import sys
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_PDF = ROOT / "ratan_patel_cv.pdf"
OUT_PNG = ROOT / "ratan_patel_cv.png"
OUT_WEBP = ROOT / "ratan_patel_cv.webp"
PHOTO_SRC = ROOT / "assets" / "ratan_enhanced_photo.png"
HTML_SNAPSHOT = ROOT / "cv-source" / "cv_print_template.html"


def build_clean_portrait_data_uri() -> str:
    """Crop neon border strips from ratan_enhanced_photo.png and emit a clean JPEG data URI."""
    im = Image.open(PHOTO_SRC).convert("RGB")
    w, h = im.size
    px = im.load()

    left = 0
    for x in range(min(120, w)):
        r, g, b = px[x, h // 2]
        if g > 140 and r < 90:
            left = x + 1
        else:
            break
    top = 0
    for y in range(min(120, h)):
        r, g, b = px[w // 2, y]
        if r < 25 and g < 25 and b < 25:
            top = y + 1
        else:
            break
    bottom = h
    for y in range(h - 1, max(0, h - 120), -1):
        r, g, b = px[w // 2, y]
        if g > 140 and r < 90:
            bottom = y
        else:
            break

    # Add a small inner safety trim and crop nicely centered around head & shoulders
    left = min(w - 10, left + 8)
    top = min(h - 10, top + 6)
    right = w - 8
    bottom = max(top + 200, bottom - 8)
    cropped = im.crop((left, top, right, bottom))

    cw, ch = cropped.size
    side = min(cw, ch)
    cx = cw // 2
    # Slightly favor upper portrait so face + blazer shoulders frame cleanly
    x0 = max(0, cx - side // 2)
    y0 = 0
    sq = cropped.crop((x0, y0, x0 + side, min(ch, y0 + side)))
    sq = sq.resize((600, 600), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    sq.save(buf, format="JPEG", quality=92, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def radar_svg() -> str:
    """Generate a crisp 6-axis vector capability radar chart."""
    cx, cy, max_r = 128, 79, 52
    axes = [
        ("VAPT & API", 96, "#10b981"),
        ("AI Red-Team", 94, "#7c3aed"),
        ("Agentic / MCP", 92, "#0ea5e9"),
        ("Dark Web OSINT", 90, "#06b6d4"),
        ("Cloud VM / Ops", 88, "#10b981"),
        ("PQC / Supply", 86, "#d97706"),
    ]
    n = len(axes)

    def pt(radius: float, idx: int) -> tuple[float, float]:
        ang = -math.pi / 2 + (2 * math.pi * idx) / n
        return cx + radius * math.cos(ang), cy + radius * math.sin(ang)

    grid_polys = []
    for lvl in (0.25, 0.5, 0.75, 1.0):
        pts = " ".join(f"{pt(max_r * lvl, i)[0]:.1f},{pt(max_r * lvl, i)[1]:.1f}" for i in range(n))
        sw = "0.9" if lvl == 1.0 else "0.55"
        col = "#94a3b8" if lvl == 1.0 else "#cbd5e1"
        grid_polys.append(f'<polygon points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}" />')

    spokes = []
    for i in range(n):
        x2, y2 = pt(max_r, i)
        spokes.append(f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#cbd5e1" stroke-width="0.6" />')

    val_coords = [pt(max_r * (score / 100.0), i) for i, (_, score, _) in enumerate(axes)]
    val_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in val_coords)

    dots = []
    labels = []
    for i, (label, score, col) in enumerate(axes):
        vx, vy = val_coords[i]
        dots.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="3.0" fill="{col}" stroke="#fff" stroke-width="1.1" />')
        lx, ly = pt(max_r + 16, i)
        anchor = "middle"
        dx = 0
        dy = 0
        if i in (1, 2):
            anchor = "start"
            dx = -4
            ly += 1
        elif i in (4, 5):
            anchor = "end"
            dx = 4
            ly += 1
        elif i == 0:
            dy = -1
        elif i == 3:
            dy = 5
        labels.append(
            f'<text x="{lx + dx:.1f}" y="{ly + dy:.1f}" text-anchor="{anchor}" '
            f'font-size="7.1" font-weight="700" fill="#0f172a" font-family="Liberation Sans, DejaVu Sans, sans-serif">{label}</text>'
            f'<text x="{lx + dx:.1f}" y="{ly + dy + 7.5:.1f}" text-anchor="{anchor}" '
            f'font-size="6.4" font-weight="700" fill="{col}" font-family="Liberation Mono, DejaVu Sans Mono, monospace">{score}%</text>'
        )

    return f"""<svg viewBox="0 0 256 168" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="6-axis cybersecurity capability radar chart">
  <defs>
    <linearGradient id="radFill" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.34"/>
      <stop offset="52%" stop-color="#0ea5e9" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#7c3aed" stop-opacity="0.34"/>
    </linearGradient>
    <linearGradient id="radStroke" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#059669"/>
      <stop offset="50%" stop-color="#0284c7"/>
      <stop offset="100%" stop-color="#7c3aed"/>
    </linearGradient>
  </defs>
  {''.join(grid_polys)}
  {''.join(spokes)}
  <text x="{cx + 3}" y="{cy - max_r * 0.5 + 3}" font-size="4.6" fill="#64748b" font-family="Liberation Mono, monospace">50</text>
  <text x="{cx + 5}" y="{cy - max_r + 10}" font-size="4.6" fill="#64748b" font-family="Liberation Mono, monospace">100</text>
  <polygon points="{val_poly}" fill="url(#radFill)" stroke="url(#radStroke)" stroke-width="1.75" stroke-linejoin="round"/>
  {''.join(dots)}
  {''.join(labels)}
</svg>"""


def ecosystem_bars_svg() -> str:
    """Horizontal vector bar chart comparing exact source-verified tool counts."""
    items = [
        ("Super Agent v2.7", 158, "url(#barEmer)"),
        ("Free Agent v2.8*", 69, "url(#barViol)"),
        ("Op. Vajra v2.11", 60, "url(#barCyan)"),
        ("Agent Starter v2.8", 39, "url(#barGold)"),
        ("VM AI Arsenal", 20, "url(#barMix)"),
    ]
    max_v = 165
    bar_x = 84
    bar_w = 138
    ticks = []
    for tv in (0, 50, 100, 150):
        tx = bar_x + (tv / max_v) * bar_w
        ticks.append(
            f'<line x1="{tx:.1f}" y1="6" x2="{tx:.1f}" y2="104" stroke="#e2e8f0" stroke-width="0.65" stroke-dasharray="2 2"/>'
            f'<text x="{tx:.1f}" y="112.5" text-anchor="middle" font-size="5.3" fill="#64748b" font-family="Liberation Mono, monospace">{tv}</text>'
        )
    rows = []
    for idx, (name, val, grad) in enumerate(items):
        y = 10 + idx * 19.5
        w = max(8, (val / max_v) * bar_w)
        rows.append(
            f'<text x="{bar_x - 5}" y="{y + 8.5}" text-anchor="end" font-size="7.0" font-weight="700" '
            f'fill="#1e293b" font-family="Liberation Sans, DejaVu Sans, sans-serif">{name}</text>'
            f'<rect x="{bar_x}" y="{y + 1.5}" width="{bar_w}" height="9.8" rx="4.9" fill="#e8eef6"/>'
            f'<rect x="{bar_x}" y="{y + 1.5}" width="{w:.1f}" height="9.8" rx="4.9" fill="{grad}"/>'
            f'<text x="{bar_x + bar_w + 5}" y="{y + 8.9}" font-size="7.3" font-weight="700" '
            f'fill="#0f172a" font-family="Liberation Mono, DejaVu Sans Mono, monospace">{val}</text>'
        )
    return f"""<svg viewBox="0 0 256 116" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Verified tool counts bar chart across Ratan Patel projects">
  <defs>
    <linearGradient id="barEmer" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#059669"/><stop offset="100%" stop-color="#34d399"/></linearGradient>
    <linearGradient id="barViol" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#6d28d9"/><stop offset="100%" stop-color="#a78bfa"/></linearGradient>
    <linearGradient id="barCyan" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#0284c7"/><stop offset="100%" stop-color="#38bdf8"/></linearGradient>
    <linearGradient id="barGold" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#b45309"/><stop offset="100%" stop-color="#f59e0b"/></linearGradient>
    <linearGradient id="barMix" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#0f766e"/><stop offset="100%" stop-color="#38bdf8"/></linearGradient>
  </defs>
  {''.join(ticks)}
  {''.join(rows)}
</svg>"""


def hex_bg_svg() -> str:
    """Subtle geometric isometric hex-mesh vector background for header."""
    polys = []
    r = 16
    dx = r * 1.5
    dy = r * math.sqrt(3)
    for col in range(-1, 36):
        for row in range(-1, 8):
            cx = col * dx
            cy = row * dy + (dy / 2 if col % 2 else 0)
            # Only scatter subtly to keep text crisp
            if (col * 7 + row * 13) % 5 not in (0, 2):
                continue
            pts = " ".join(
                f"{cx + r * 0.88 * math.cos(math.pi / 3 * k):.1f},{cy + r * 0.88 * math.sin(math.pi / 3 * k):.1f}"
                for k in range(6)
            )
            op = 0.045 if (col + row) % 2 == 0 else 0.085
            stroke = "#34d399" if col % 3 == 0 else ("#38bdf8" if col % 3 == 1 else "#a78bfa")
            polys.append(f'<polygon points="{pts}" fill="none" stroke="{stroke}" stroke-opacity="{op:.3f}" stroke-width="0.7"/>')
    return (
        '<svg viewBox="0 0 794 150" preserveAspectRatio="xMidYMid slice" '
        'xmlns="http://www.w3.org/2000/svg" class="hdr-mesh">'
        + "".join(polys)
        + "</svg>"
    )


def build_html(portrait_uri: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Ratan Kumar Patel — Cybersecurity, AI Red Team &amp; Cloud VM CV</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 0;
  }}
  :root {{
    --obs: #050b16;
    --obs2: #0c1a30;
    --obs3: #151433;
    --emer: #10b981;
    --emer-d: #047857;
    --mint: #34d399;
    --cyan: #0ea5e9;
    --cyan-l: #38bdf8;
    --cyan-d: #0369a1;
    --violet: #7c3aed;
    --violet-l: #a78bfa;
    --violet-d: #5b21b6;
    --gold: #d97706;
    --gold-l: #fbbf24;
    --paper: #fcfdff;
    --card: #f4f7fc;
    --card-b: #dde5f0;
    --ink: #0f172a;
    --ink2: #334155;
    --mut: #52627a;
    --sans: "Liberation Sans", "FreeSans", "DejaVu Sans", system-ui, sans-serif;
    --mono: "Liberation Mono", "DejaVu Sans Mono", ui-monospace, monospace;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 210mm;
    height: 297mm;
    background: var(--paper);
    color: var(--ink);
    font-family: var(--sans);
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
    overflow: hidden;
  }}
  a {{ color: inherit; text-decoration: none; }}

  .page {{
    width: 794px;
    height: 1122px;
    position: relative;
    background: var(--paper);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}

  /* ===== HEADER ===== */
  .hdr {{
    position: relative;
    height: 138px;
    background:
      radial-gradient(430px 180px at 88% 8%, rgba(124,58,237,0.38), transparent 65%),
      radial-gradient(360px 190px at 14% 18%, rgba(16,185,129,0.28), transparent 64%),
      radial-gradient(300px 140px at 56% 100%, rgba(14,165,233,0.24), transparent 68%),
      linear-gradient(125deg, var(--obs) 0%, var(--obs2) 56%, var(--obs3) 100%);
    color: #fff;
    padding: 10px 20px 12px 20px;
    display: flex;
    align-items: center;
    gap: 14px;
    flex-shrink: 0;
    overflow: hidden;
  }}
  .hdr-mesh {{
    position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none;
  }}
  .hdr-bar {{
    position: absolute; left: 0; right: 0; bottom: 0; height: 3.5px;
    background: linear-gradient(90deg, #10b981 0%, #38bdf8 48%, #a78bfa 78%, #f59e0b 100%);
  }}
  .portrait-wrap {{
    position: relative; z-index: 2;
    width: 104px; height: 104px;
    flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
  }}
  .portrait-gyro {{
    position: absolute; inset: -6px; width: 116px; height: 116px; pointer-events: none;
  }}
  .portrait-img {{
    width: 82px; height: 82px;
    border-radius: 50%;
    object-fit: cover;
    object-position: 50% 18%;
    border: 2.2px solid #34d399;
    box-shadow: 0 0 0 2px rgba(56,189,248,0.45), 0 8px 22px rgba(0,0,0,0.55);
    display: block;
    position: relative; z-index: 2;
  }}

  .hdr-center {{
    position: relative; z-index: 2; flex: 1; min-width: 0;
  }}
  .name-row {{
    display: flex; align-items: baseline; gap: 8px; flex-wrap: nowrap;
  }}
  .name {{
    font-size: 24.5px;
    font-weight: 700;
    letter-spacing: 0.025em;
    line-height: 1.05;
    color: #f8fafc;
  }}
  .name .accent {{
    color: #34d399;
  }}
  .tagline {{
    margin-top: 3px;
    font-size: 9.6px;
    font-weight: 700;
    letter-spacing: 0.015em;
    color: #a5f3fc;
  }}
  .tagline span.dot {{ color: #a78bfa; margin: 0 4px; }}
  .hdr-pills {{
    display: flex; flex-wrap: wrap; gap: 4px; margin-top: 5px;
  }}
  .hpill {{
    font-family: var(--mono);
    font-size: 6.65px;
    font-weight: 700;
    padding: 1.8px 6.2px;
    border-radius: 999px;
    letter-spacing: 0.02em;
    background: rgba(16,185,129,0.16);
    border: 0.8px solid rgba(52,211,153,0.6);
    color: #a7f3d0;
  }}
  .hpill.gold {{
    background: rgba(245,158,11,0.18);
    border-color: rgba(251,191,36,0.72);
    color: #fde68a;
  }}
  .hpill.vio {{
    background: rgba(139,92,246,0.2);
    border-color: rgba(167,139,250,0.65);
    color: #ddd6fe;
  }}
  .hdr-contacts {{
    margin-top: 6px;
    display: flex; flex-direction: column; gap: 2.2px;
    font-size: 7.35px; color: #dbeafe;
  }}
  .crow {{
    display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
  }}
  .citem {{
    display: inline-flex; align-items: center; gap: 3px;
    white-space: nowrap;
  }}
  .citem svg {{ width: 8.5px; height: 8.5px; flex-shrink: 0; opacity: 0.92; }}
  .citem.lnk {{ color: #7dd3fc; font-weight: 700; }}

  /* Right telemetry seal */
  .hdr-right {{
    position: relative; z-index: 2;
    width: 124px; flex-shrink: 0;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 4.5px;
  }}
  .ready-pill {{
    width: 100%;
    font-family: var(--mono);
    font-size: 6.1px;
    font-weight: 700;
    letter-spacing: 0.04em;
    padding: 2.5px 6px;
    border-radius: 999px;
    background: linear-gradient(90deg, #10b981, #0ea5e9);
    color: #031510;
    text-align: center;
    white-space: nowrap;
  }}
  .seal-box {{
    width: 100%; height: 82px;
    background: rgba(6,16,32,0.72);
    border: 0.9px solid rgba(56,189,248,0.48);
    border-radius: 10px;
    padding: 2px;
    display: flex; align-items: center; justify-content: center;
  }}

  /* ===== CONTENT WRAP ===== */
  .content {{
    flex: 1;
    min-height: 0;
    padding: 8px 17px 7px 17px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}

  /* ===== KPI STRIP ===== */
  .kpis {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 6.5px;
    flex-shrink: 0;
  }}
  .kpi {{
    background: #fff;
    border: 0.9px solid var(--card-b);
    border-top: 2.6px solid var(--kc, var(--emer));
    border-radius: 7px;
    padding: 4.8px 8px 4.5px;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
  }}
  .kpi-num {{
    font-size: 13.5px;
    font-weight: 700;
    color: var(--kc, var(--emer-d));
    line-height: 1.05;
    letter-spacing: -0.02em;
  }}
  .kpi-lbl {{
    font-size: 6.3px;
    font-weight: 700;
    color: var(--ink);
    margin-top: 1.5px;
    text-transform: uppercase;
    letter-spacing: 0.03em;
  }}
  .kpi-sub {{
    font-size: 5.9px;
    color: var(--mut);
    margin-top: 1px;
    line-height: 1.15;
  }}
  .kpi-bar {{
    margin-top: 3px;
    height: 3px;
    border-radius: 99px;
    background: #e2e8f0;
    overflow: hidden;
  }}
  .kpi-bar > span {{
    display: block; height: 100%; border-radius: 99px; background: var(--kc, var(--emer));
  }}

  /* ===== PIPELINE GRAPHIC ===== */
  .pipeline {{
    background: linear-gradient(90deg, #071426 0%, #0d2038 50%, #17133a 100%);
    border-radius: 7px;
    padding: 4.8px 10px;
    display: grid;
    grid-template-columns: 1fr 14px 1fr 14px 1fr 14px 1fr;
    align-items: center;
    color: #fff;
    flex-shrink: 0;
  }}
  .pstep {{
    display: flex; align-items: center; gap: 5.5px;
  }}
  .pnum {{
    font-family: var(--mono);
    font-size: 7.2px;
    font-weight: 700;
    width: 18px; height: 18px;
    border-radius: 4.5px;
    display: flex; align-items: center; justify-content: center;
    background: var(--pc, #10b981);
    color: #04131a;
    flex-shrink: 0;
  }}
  .ptxt b {{
    display: block;
    font-size: 6.75px;
    letter-spacing: 0.03em;
    color: #f8fafc;
  }}
  .ptxt span {{
    display: block;
    font-size: 5.85px;
    color: #cbd5e1;
    line-height: 1.16;
  }}
  .parrow {{
    text-align: center; color: #38bdf8; font-size: 10.5px; font-weight: 700; opacity: 0.85;
  }}

  /* ===== MAIN 2-COL GRID ===== */
  .cols {{
    display: grid;
    grid-template-columns: 1.62fr 1fr;
    gap: 10px;
    flex: 1;
    min-height: 0;
    align-items: stretch;
  }}
  .col-l, .col-r {{
    display: flex; flex-direction: column; gap: 5.8px; min-width: 0; min-height: 0;
  }}

  .sec-hd {{
    display: flex; align-items: center; gap: 5px;
    border-bottom: 1.3px solid #cbd5e1;
    padding-bottom: 2.2px;
    margin-bottom: 3.5px;
    position: relative;
  }}
  .sec-hd::after {{
    content: "";
    position: absolute; left: 0; bottom: -1.3px; width: 62px; height: 2px;
    background: var(--sa, var(--emer));
  }}
  .sec-dot {{
    width: 6px; height: 6px; transform: rotate(45deg);
    background: var(--sa, var(--emer)); flex-shrink: 0; margin-left: 1px;
  }}
  .sec-hd h2 {{
    font-size: 8.4px;
    font-weight: 700;
    letter-spacing: 0.055em;
    text-transform: uppercase;
    color: var(--ink);
  }}
  .sec-hd .sec-tag {{
    margin-left: auto;
    font-family: var(--mono);
    font-size: 5.8px;
    font-weight: 700;
    color: var(--sa, var(--emer-d));
  }}

  /* Summary */
  .summary {{
    font-size: 7.35px;
    line-height: 1.37;
    color: var(--ink2);
    background: linear-gradient(135deg, #f0fdf8 0%, #f0f9ff 55%, #f5f3ff 100%);
    border: 0.85px solid #d3e3f1;
    border-left: 3.2px solid var(--emer);
    border-radius: 6px;
    padding: 5px 8.5px;
  }}
  .summary strong {{ color: var(--ink); }}

  /* Experience */
  .exp-item {{
    background: #fff;
    border: 0.8px solid var(--card-b);
    border-left: 2.8px solid var(--ec, var(--violet));
    border-radius: 6px;
    padding: 4.6px 8px;
    margin-bottom: 4.2px;
  }}
  .exp-item:last-child {{ margin-bottom: 0; }}
  .exp-top {{
    display: flex; justify-content: space-between; align-items: baseline; gap: 6px;
  }}
  .exp-role {{ font-size: 8.05px; font-weight: 700; color: var(--ink); }}
  .exp-date {{
    font-family: var(--mono); font-size: 6.35px; font-weight: 700;
    color: var(--ec, var(--violet-d)); white-space: nowrap;
  }}
  .exp-org {{
    font-size: 6.85px; font-weight: 700; color: var(--ec, var(--violet-d));
    margin-bottom: 1.8px;
  }}
  .exp-org a {{ color: var(--cyan-d); text-decoration: underline; text-underline-offset: 1px; }}
  .exp-ul {{
    list-style: none; padding-left: 0; display: flex; flex-direction: column; gap: 1.6px;
  }}
  .exp-ul li {{
    font-size: 6.9px; line-height: 1.3; color: var(--ink2);
    padding-left: 8px; position: relative;
  }}
  .exp-ul li::before {{
    content: "▸"; position: absolute; left: 0; top: 0;
    color: var(--ec, var(--emer)); font-size: 6.7px;
  }}
  .exp-ul li strong {{ color: var(--ink); }}

  /* Projects 2x4 Grid */
  .proj-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4.8px;
    flex: 1;
    min-height: 0;
  }}
  .pcard {{
    background: var(--card);
    border: 0.8px solid var(--card-b);
    border-top: 2.3px solid var(--pc, var(--emer));
    border-radius: 6px;
    padding: 4.2px 6.5px 3.8px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .pcard-top {{
    display: flex; justify-content: space-between; align-items: flex-start; gap: 4px;
  }}
  .pcard-title {{
    font-size: 7.35px; font-weight: 700; color: var(--ink); line-height: 1.13;
  }}
  .pver {{
    font-family: var(--mono);
    font-size: 5.7px;
    font-weight: 700;
    padding: 1px 4px;
    border-radius: 4px;
    background: var(--pbg, #d1fae5);
    color: var(--ptc, #065f46);
    white-space: nowrap;
    flex-shrink: 0;
  }}
  .pcard-sub {{
    font-size: 5.95px; font-weight: 700; color: var(--pc, var(--emer-d));
    margin-top: 1px;
  }}
  .pcard-desc {{
    font-size: 6.28px; line-height: 1.27; color: var(--ink2);
    margin-top: 1.8px;
  }}
  .pcard-desc strong {{ color: var(--ink); }}
  .pcard-link {{
    margin-top: 2.5px;
    font-family: var(--mono);
    font-size: 5.65px;
    font-weight: 700;
    color: var(--cyan-d);
    display: inline-block;
  }}

  /* Live Cloud Workstations Strip */
  .vm-strip {{
    background: linear-gradient(125deg, #061326 0%, #0d213a 60%, #1a1540 100%);
    border-radius: 6.5px;
    padding: 4.8px 8px;
    color: #e2e8f0;
    display: flex; flex-direction: column; gap: 3px;
    flex-shrink: 0;
  }}
  .vm-strip-hd {{
    display: flex; justify-content: space-between; align-items: center;
    font-family: var(--mono); font-size: 6.05px; font-weight: 700; color: #34d399;
    letter-spacing: 0.035em;
  }}
  .vm-strip-hd span:last-child {{ color: #fde68a; }}
  .vm-nodes {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 4.5px;
  }}
  .vm-node {{
    background: rgba(255,255,255,0.06);
    border: 0.7px solid rgba(56,189,248,0.28);
    border-radius: 4.5px;
    padding: 3px 5px;
  }}
  .vm-node b {{
    display: flex; align-items: center; gap: 3px;
    font-size: 6.1px; color: #f8fafc;
  }}
  .vm-node b i {{
    display: inline-block; width: 4.2px; height: 4.2px; border-radius: 50%; background: var(--nd, #34d399);
  }}
  .vm-node span {{
    display: block; font-family: var(--mono); font-size: 5.3px; color: #94a3b8; margin-top: 0.8px;
  }}

  /* Right column cards */
  .rcard {{
    background: #fff;
    border: 0.8px solid var(--card-b);
    border-radius: 6.5px;
    padding: 4.6px 7.2px;
  }}
  .rcard.tinted {{
    background: linear-gradient(155deg, #f8fafc 0%, #eff6ff 100%);
  }}
  .rcard.osint {{
    background: linear-gradient(135deg, #f5f3ff 0%, #eef2ff 100%);
    border-color: #d8d4f8;
    border-left: 2.8px solid var(--violet);
  }}
  .chart-note {{
    font-size: 5.55px; color: var(--mut); text-align: center; margin-top: 0.5px;
    font-family: var(--mono);
  }}

  /* Chips */
  .chips {{
    display: flex; flex-wrap: wrap; gap: 2.8px;
  }}
  .chip {{
    font-family: var(--mono);
    font-size: 5.85px;
    font-weight: 700;
    padding: 1.6px 4.8px;
    border-radius: 4px;
    background: #ecfdf5;
    color: #065f46;
    border: 0.6px solid #a7f3d0;
  }}
  .chip.c {{ background: #e0f2fe; color: #075985; border-color: #bae6fd; }}
  .chip.v {{ background: #ede9fe; color: #5b21b6; border-color: #ddd6fe; }}
  .chip.g {{ background: #fef3c7; color: #92400e; border-color: #fde68a; }}

  /* Education */
  .edu-item {{
    padding: 2.5px 0;
    border-bottom: 0.6px dashed #dbe4ef;
  }}
  .edu-item:last-child {{ border-bottom: none; padding-bottom: 0; }}
  .edu-item b {{ display: block; font-size: 6.9px; color: var(--ink); line-height: 1.18; }}
  .edu-item span {{ display: block; font-size: 6.1px; color: var(--mut); line-height: 1.2; }}
  .edu-item .badge-line {{ color: #b45309; font-weight: 700; font-family: var(--mono); font-size: 5.85px; }}

  /* OSINT text */
  .osint-p {{
    font-size: 6.15px; line-height: 1.3; color: #312e81;
  }}
  .osint-p b {{ color: #4c1d95; }}

  /* Arsenal 2-col */
  .arsenal {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 3.8px 7px;
    font-size: 6.1px; line-height: 1.28; color: var(--ink2);
  }}
  .arsenal b {{ display: block; color: var(--ink); font-size: 6.25px; margin-bottom: 0.8px; }}

  /* Web Apps strip */
  .web-strip {{
    background: linear-gradient(90deg, #ecfdf5 0%, #eff6ff 52%, #f5f3ff 100%);
    border: 0.8px solid #cbd5e1;
    border-radius: 6px;
    padding: 3.8px 8px;
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
    font-size: 6.15px; color: var(--ink2);
    flex-shrink: 0;
  }}
  .web-strip b {{ color: var(--ink); }}
  .web-links {{
    display: flex; gap: 4.5px; flex-wrap: nowrap;
    font-family: var(--mono); font-size: 5.8px; font-weight: 700;
  }}
  .web-links a {{
    color: var(--cyan-d); background: #fff; border: 0.7px solid #cbd5e1;
    border-radius: 4px; padding: 1.6px 5px;
  }}

  /* ===== FOOTER ===== */
  .ftr {{
    height: 28px;
    background: #06101f;
    color: #cbd5e1;
    padding: 0 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 6.3px;
    font-family: var(--mono);
    flex-shrink: 0;
    border-top: 2px solid transparent;
    border-image: linear-gradient(90deg, #10b981, #38bdf8, #a78bfa, #f59e0b) 1;
  }}
  .ftr a {{ color: #7dd3fc; font-weight: 700; }}
  .ftr .sep {{ color: #475569; margin: 0 5px; }}
</style>
</head>
<body>
<div class="page">

  <!-- HEADER -->
  <header class="hdr">
    {hex_bg_svg()}
    <div class="portrait-wrap">
      <svg class="portrait-gyro" viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <ellipse cx="60" cy="60" rx="54" ry="27" transform="rotate(-24 60 60)" fill="none" stroke="#38bdf8" stroke-opacity="0.65" stroke-width="1.1" stroke-dasharray="4 3"/>
        <ellipse cx="60" cy="60" rx="51" ry="24" transform="rotate(26 60 60)" fill="none" stroke="#34d399" stroke-opacity="0.72" stroke-width="1.15"/>
        <ellipse cx="60" cy="60" rx="56" ry="32" transform="rotate(52 60 60)" fill="none" stroke="#a78bfa" stroke-opacity="0.45" stroke-width="0.9" stroke-dasharray="2 3"/>
        <circle cx="108" cy="39" r="2.6" fill="#38bdf8"/>
        <circle cx="14" cy="79" r="2.4" fill="#34d399"/>
        <circle cx="60" cy="6" r="2.1" fill="#fbbf24"/>
      </svg>
      <img class="portrait-img" src="{portrait_uri}" alt="Ratan Kumar Patel portrait">
    </div>

    <div class="hdr-center">
      <div class="name-row">
        <h1 class="name">RATAN KUMAR <span class="accent">PATEL</span></h1>
      </div>
      <div class="tagline">
        Ethical Hacker &amp; VAPT Lead<span class="dot">●</span>AI Red Team Specialist<span class="dot">●</span>Cloud VM Architect<span class="dot">●</span>Dark Web OSINT
      </div>
      <div class="hdr-pills">
        <span class="hpill gold">CEH v12 · ECC92840</span>
        <span class="hpill">MS Cybersecurity · WGU USA</span>
        <span class="hpill vio">OWASP ASI01–10 · MCP 2026</span>
        <span class="hpill">Indian Passport (2029) · EN/HI</span>
      </div>
      <div class="hdr-contacts">
        <div class="crow">
          <span class="citem">
            <svg viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2.4"><path d="M12 22s7-6 7-12a7 7 0 1 0-14 0c0 6 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/></svg>
            South Extension, New Delhi
          </span>
          <a class="citem lnk" href="tel:+918700914564">
            <svg viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2.4"><path d="M22 16.9v3a2 2 0 0 1-2.2 2A19.8 19.8 0 0 1 3.1 5.2 2 2 0 0 1 5.1 3h3a2 2 0 0 1 2 1.7c.1 1 .4 2 .7 2.8a2 2 0 0 1-.4 2.1L9.1 10.9a16 16 0 0 0 4 4l1.3-1.3a2 2 0 0 1 2.1-.4c.8.3 1.8.6 2.8.7A2 2 0 0 1 22 16.9z"/></svg>
            +91 8700914564
          </a>
          <a class="citem lnk" href="mailto:patelratan460@gmail.com">
            <svg viewBox="0 0 24 24" fill="none" stroke="#fbbf24" stroke-width="2.4"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>
            patelratan460@gmail.com
          </a>
        </div>
        <div class="crow">
          <a class="citem lnk" href="https://ratan-patel.github.io/">ratan-patel.github.io</a>
          <a class="citem lnk" href="https://github.com/Ratan-patel">github.com/Ratan-patel</a>
          <a class="citem lnk" href="https://www.linkedin.com/in/ratan-kumar-patel-032a43367/">LinkedIn ↗</a>
          <a class="citem lnk" href="https://swastik-equator.vercel.app/">swastik-equator.vercel.app</a>
        </div>
      </div>
    </div>

    <div class="hdr-right">
      <div class="ready-pill">AVAILABLE · GLOBAL REMOTE</div>
      <div class="seal-box">
        <svg viewBox="0 0 108 78" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="326 tools and 9 repositories telemetry seal">
          <defs>
            <linearGradient id="sealG" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#34d399"/>
              <stop offset="55%" stop-color="#38bdf8"/>
              <stop offset="100%" stop-color="#a78bfa"/>
            </linearGradient>
          </defs>
          <circle cx="54" cy="39" r="33" fill="none" stroke="#1e3a5f" stroke-width="5.5"/>
          <circle cx="54" cy="39" r="33" fill="none" stroke="url(#sealG)" stroke-width="5.5" stroke-dasharray="170 208" stroke-linecap="round" transform="rotate(-90 54 39)"/>
          <circle cx="54" cy="39" r="27" fill="none" stroke="#a78bfa" stroke-opacity="0.4" stroke-width="0.9" stroke-dasharray="2.5 2.5"/>
          <text x="54" y="34" text-anchor="middle" font-size="14.5" font-weight="700" fill="#f8fafc" font-family="Liberation Sans, sans-serif">326</text>
          <text x="54" y="43.5" text-anchor="middle" font-size="5.3" font-weight="700" fill="#34d399" font-family="Liberation Mono, monospace">AGENT TOOLS</text>
          <text x="54" y="51.5" text-anchor="middle" font-size="4.6" font-weight="700" fill="#fde68a" font-family="Liberation Mono, monospace">9 REPOS · v2.9</text>
        </svg>
      </div>
    </div>
    <div class="hdr-bar"></div>
  </header>

  <main class="content">
    <!-- 5 KPI CARDS -->
    <section class="kpis">
      <div class="kpi" style="--kc:#10b981;">
        <div class="kpi-num">10+ Yrs</div>
        <div class="kpi-lbl">Cybersecurity</div>
        <div class="kpi-sub">6+ yrs front-line VAPT &amp; training</div>
        <div class="kpi-bar"><span style="width:94%"></span></div>
      </div>
      <div class="kpi" style="--kc:#0ea5e9;">
        <div class="kpi-num">500+</div>
        <div class="kpi-lbl">Professionals Trained</div>
        <div class="kpi-sub">Corporate workshops &amp; CTFs</div>
        <div class="kpi-bar"><span style="width:92%"></span></div>
      </div>
      <div class="kpi" style="--kc:#7c3aed;">
        <div class="kpi-num">326 Tools</div>
        <div class="kpi-lbl">4 AI Agent Engines</div>
        <div class="kpi-sub">158 + 69 + 60 + 39 verified</div>
        <div class="kpi-bar"><span style="width:97%"></span></div>
      </div>
      <div class="kpi" style="--kc:#d97706;">
        <div class="kpi-num">9 Repos</div>
        <div class="kpi-lbl">GitHub Ecosystem</div>
        <div class="kpi-sub">OS, VM, Agents, Web Apps &amp; Labs</div>
        <div class="kpi-bar"><span style="width:90%"></span></div>
      </div>
      <div class="kpi" style="--kc:#0891b2;">
        <div class="kpi-num">16GB Pro</div>
        <div class="kpi-lbl">Cloud AI VM v2.9</div>
        <div class="kpi-sub">QEMU+noVNC, bwrap &amp; AI copilot</div>
        <div class="kpi-bar"><span style="width:95%"></span></div>
      </div>
    </section>

    <!-- 4-STAGE 2026 PIPELINE -->
    <section class="pipeline" aria-label="2026 AI Red-Team & Security Workflow">
      <div class="pstep" style="--pc:#34d399;">
        <div class="pnum">01</div>
        <div class="ptxt"><b>RECON &amp; DARK WEB CTI</b><span>Tor/Ahmia · Leak Intel · Passive Probe · CIDR</span></div>
      </div>
      <div class="parrow">▸</div>
      <div class="pstep" style="--pc:#a78bfa;">
        <div class="pnum">02</div>
        <div class="ptxt"><b>VAPT &amp; AI RED-TEAM</b><span>OWASP 2025 · ASI01–10 · Garak · Promptfoo</span></div>
      </div>
      <div class="parrow">▸</div>
      <div class="pstep" style="--pc:#38bdf8;">
        <div class="pnum">03</div>
        <div class="ptxt"><b>SANDBOX &amp; CLOUD VM</b><span>QEMU -sandbox on · bwrap · eBPF · RoE Gates</span></div>
      </div>
      <div class="parrow">▸</div>
      <div class="pstep" style="--pc:#fbbf24;">
        <div class="pnum">04</div>
        <div class="ptxt"><b>BOM, PQC &amp; REPORTING</b><span>CycloneDX 1.7 · FIPS 203–205 · SARIF · OpenVEX</span></div>
      </div>
    </section>

    <!-- TWO COLUMNS -->
    <div class="cols">
      <!-- LEFT COLUMN -->
      <div class="col-l">
        <!-- SUMMARY -->
        <section>
          <div class="sec-hd" style="--sa:#10b981;">
            <span class="sec-dot"></span><h2>Executive Summary</h2>
            <span class="sec-tag">UPDATED DEC 2026</span>
          </div>
          <p class="summary">
            EC-Council <strong>CEH v12 (ECC92840)</strong>-certified Offensive Security Practitioner, <strong>AI Red Team Lead</strong>, Cloud VM Architect, and Dark Web OSINT Researcher with <strong>10+ years in cybersecurity</strong> (6+ front-line). Creator of a <strong>9-repo, 326-tool</strong> open-source &amp; live-web AI security ecosystem spanning <strong>Ratan OS Cloud VM v2.9.0</strong> (16GB Pro Codespaces, QEMU+noVNC, CycloneDX 1.7 ML-BOM/CBOM), <strong>Super Agent v2.7.0</strong> (158 tools), <strong>Operation Vajra v2.11.0</strong> (60 tools), <strong>5 keyless AI web apps</strong>, and <strong>Ratan OS v1.7.0 Live ISO</strong>. Proven track record training <strong>500+</strong> professionals across VAPT, OWASP Web/API/Agentic AI, and authorized CTI.
          </p>
        </section>

        <!-- EXPERIENCE -->
        <section>
          <div class="sec-hd" style="--sa:#7c3aed;">
            <span class="sec-dot"></span><h2>Professional Experience</h2>
            <span class="sec-tag">2014 – PRESENT</span>
          </div>

          <div class="exp-item" style="--ec:#7c3aed;">
            <div class="exp-top">
              <div class="exp-role">Founder, Ethical Hacker &amp; AI Red Team Lead</div>
              <div class="exp-date">2024 – PRESENT</div>
            </div>
            <div class="exp-org">Swastik Equator · New Delhi &amp; Global Remote · <a href="https://swastik-equator.vercel.app/">swastik-equator.vercel.app</a></div>
            <ul class="exp-ul">
              <li>Deliver authorized Web/API, cloud, and AI/LLM VAPT engagements with <strong>CVSS v4.0 + EPSS/KEV</strong> risk triage, executive remediation roadmaps, and SARIF 2.1.0 / OpenVEX v0.2 outputs.</li>
              <li>Architected <strong>Ratan OS Cloud VM v2.9.0</strong> (16GB Pro Codespace, 8GB guest RAM, QEMU <code>-sandbox on</code>, <code>bubblewrap</code>, keyless AI copilot w/ <code>ASI03</code> redaction) &amp; <strong>Super Agent v2.7 (158 tools)</strong> + <strong>Vajra v2.11 (60 tools)</strong>.</li>
              <li>Launched <strong>5 standalone keyless AI web apps</strong> + <strong>Ratan AI v2.4</strong> workbench backed by a live Gemini API proxy (<code>free-super-agent-ratan.vercel.app</code>) for instant zero-setup browser &amp; Android access.</li>
              <li>Lead Dark Web CTI monitoring (Tor/Ahmia/DeepDarkCTI/LeakOSINT) and train <strong>500+</strong> learners in OWASP Top 10:2025, prompt-injection defense, MCP 2026-07-28 security, and CTF operations.</li>
            </ul>
          </div>

          <div class="exp-item" style="--ec:#0284c7;">
            <div class="exp-top">
              <div class="exp-role">Ethical Hacking Trainer &amp; Security Consultant</div>
              <div class="exp-date">2020 – 2024</div>
            </div>
            <div class="exp-org">Appin Technology · New Delhi</div>
            <ul class="exp-ul">
              <li>Executed manual and automated VAPT across network perimeters, firewalls, and enterprise web/API targets using Burp Suite, Nmap, Nessus, Nuclei, and OWASP ZAP.</li>
              <li>Reviewed firewall policies and threat patterns; authored executive security assessment reports with prioritized risk-mitigation recommendations.</li>
              <li>Supported enterprise security operations through security monitoring, exploit validation, and compliance audit documentation.</li>
            </ul>
          </div>

          <div class="exp-item" style="--ec:#059669;">
            <div class="exp-top">
              <div class="exp-role">Ethical Hacking Trainer</div>
              <div class="exp-date">2014 – 2020</div>
            </div>
            <div class="exp-org">Cyber Huntez · Lucknow</div>
            <ul class="exp-ul">
              <li>Delivered hands-on ethical hacking instruction across network, web, and Linux system exploitation using structured lab exercises and exploit-first virtual labs.</li>
              <li>Developed practical courseware and mentored aspiring practitioners through regional CTF challenges and responsible vulnerability discovery capstones.</li>
            </ul>
          </div>
        </section>

        <!-- ALL LATEST GITHUB PROJECTS & CLOUD VM -->
        <section style="flex:1; display:flex; flex-direction:column;">
          <div class="sec-hd" style="--sa:#0ea5e9;">
            <span class="sec-dot"></span><h2>GitHub Ecosystem, Cloud VM &amp; Web Apps</h2>
            <span class="sec-tag">ALL 9 REPOS · LIVE &amp; OPEN-SOURCE</span>
          </div>
          <div class="proj-grid">
            <div class="pcard" style="--pc:#0ea5e9; --pbg:#e0f2fe; --ptc:#075985;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">Ratan OS Cloud VM Workstation</div>
                  <span class="pver">v2.9.0</span>
                </div>
                <div class="pcard-sub">4c/16GB Pro · QEMU+noVNC · 20 AI Tools</div>
                <p class="pcard-desc">Passwordless <strong>vm-cockpit</strong> (<code>:8090</code>), 8GB guest RAM (<code>:6080</code>), keyless AI w/ <strong>ASI03</strong> redaction, <code>vmctl mlbom</code> (CDX 1.7), <code>ai-tools</code> (Garak, Promptfoo, PyRIT, Syft, OSV, Cosign, SLSA v1.2, bwrap, Tetragon/Falco, Ollama), <code>mcp-audit</code> &amp; <code>-sandbox on</code>.</p>
              </div>
              <a class="pcard-link" href="https://github.com/Ratan-patel/ratan-os-vm">github.com/Ratan-patel/ratan-os-vm ↗</a>
            </div>

            <div class="pcard" style="--pc:#10b981; --pbg:#d1fae5; --ptc:#065f46;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">RatanSec Super Agent</div>
                  <span class="pver">v2.7.0 · 158</span>
                </div>
                <div class="pcard-sub">RoE-Enforced AI Console · pro-16gb</div>
                <p class="pcard-desc"><strong>158 tools</strong> w/ scope allow-lists &amp; approval gates. OWASP 2025, CDX 1.7 CBOM, OpenVEX v0.2, Sigma v2, CVSS v4.0 + EPSS v4 + KEV, OpenGrep, Caido, BloodHound CE, Garak &amp; <code>ratan-workstation</code> CLI.</p>
              </div>
              <a class="pcard-link" href="https://ratan-patel.github.io/superagent-app.html">ratan-patel.github.io/superagent-app.html ↗</a>
            </div>

            <div class="pcard" style="--pc:#7c3aed; --pbg:#ede9fe; --ptc:#5b21b6;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">Operation Vajra AI Agent</div>
                  <span class="pver">v2.11.0 · 60</span>
                </div>
                <div class="pcard-sub">9 Categories · Termux / Android / vajra-16gb</div>
                <p class="pcard-desc">Zero-dep Python ethical hacking &amp; Dark Web OSINT agent: <strong>60 tools</strong>, 5 guided missions, passive probe, Nmap XML, SHA-256 hash-chained audit, SARIF 2.1.0 &amp; 16GB Codespace.</p>
              </div>
              <a class="pcard-link" href="https://ratan-patel.github.io/vajra-app.html">ratan-patel.github.io/vajra-app.html ↗</a>
            </div>

            <div class="pcard" style="--pc:#0891b2; --pbg:#cffafe; --ptc:#155e75;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">Ratan AI &amp; 5 Keyless Web Apps</div>
                  <span class="pver">v2.4 · LIVE</span>
                </div>
                <div class="pcard-sub">Zero-API-Key Browser + Android APK</div>
                <p class="pcard-desc">Live Gemini failover backend, <strong>ASI03</strong> secret guard, PQC FIPS <strong>203/204/205</strong> &amp; CDX 1.7 CBOM via <code>online.html</code>, <code>vajra-app</code>, <code>superagent-app</code>, <code>ratan-agent-app</code> &amp; <code>ratan-os-app</code>.</p>
              </div>
              <a class="pcard-link" href="https://ratan-patel.github.io/online.html">ratan-patel.github.io/online.html ↗</a>
            </div>

            <div class="pcard" style="--pc:#059669; --pbg:#d1fae5; --ptc:#065f46;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">Ratan OS Live Security ISO</div>
                  <span class="pver">v1.7.0</span>
                </div>
                <div class="pcard-sub">Debian Trixie XFCE · Lite GUI 7.3 ISO</div>
                <p class="pcard-desc">SHA-256 verified live distro w/ offline <strong>Qwen3-4B</strong> AI, <code>ratan-audit --sbom --cbom --sarif</code> (CDX 1.6/1.7 PQC audit) &amp; reproducible live-build configs.</p>
              </div>
              <a class="pcard-link" href="https://github.com/Ratan-patel/ratan-os">github.com/Ratan-patel/ratan-os ↗</a>
            </div>

            <div class="pcard" style="--pc:#6d28d9; --pbg:#ede9fe; --ptc:#4c1d95;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">Free Super Agent Backend*</div>
                  <span class="pver">v2.8.0 · 69</span>
                </div>
                <div class="pcard-sub">Live Keyless Gemini API · Vercel</div>
                <p class="pcard-desc"><strong>69 built-in tools</strong> powering <code>/api/chat</code> across all web apps. SSRF &amp; ReDoS hardened, OWASP 2025 / ASI01–10 &amp; EU CRA Art. 14 reporting (*private repo).</p>
              </div>
              <a class="pcard-link" href="https://free-super-agent-ratan.vercel.app/">free-super-agent-ratan.vercel.app ↗</a>
            </div>

            <div class="pcard" style="--pc:#d97706; --pbg:#fef3c7; --ptc:#92400e;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">Agent Starter (Cloudflare)</div>
                  <span class="pver">v2.8.0 · 39</span>
                </div>
                <div class="pcard-sub">Workers AI · Durable SQLite Memory</div>
                <p class="pcard-desc"><strong>39 verified tools</strong> w/ compile-time parity, SSRF guards, <code>MCP 2026-07-28</code>, PQC FIPS <strong>203–205</strong>, OpenVEX, Sigma v2 &amp; SARIF 2.1.0.</p>
              </div>
              <a class="pcard-link" href="https://github.com/Ratan-patel/agent-starter">github.com/Ratan-patel/agent-starter ↗</a>
            </div>

            <div class="pcard" style="--pc:#334155; --pbg:#e2e8f0; --ptc:#0f172a;">
              <div>
                <div class="pcard-top">
                  <div class="pcard-title">RATAN CLI · Swastik · Lab &amp; SEO</div>
                  <span class="pver">v2.8 / v2.1</span>
                </div>
                <div class="pcard-sub">Terminal AI · Corporate Site · Interactive Lab</div>
                <p class="pcard-desc">CLI (<code>/cve-triage</code>, <code>/sigma</code>, <code>/eu-cra</code>, <code>/pqc</code>, <code>/mcp-audit</code>), <strong>Swastik Equator</strong> A+ CSP site, WebCrypto Security Lab &amp; Portfolio SEO repo.</p>
              </div>
              <a class="pcard-link" href="https://swastik-equator.vercel.app/">swastik-equator.vercel.app · /lab.html ↗</a>
            </div>
          </div>

          <!-- CLOUD WORKSTATION TOPOLOGY STRIP -->
          <div class="vm-strip" style="margin-top:6px;">
            <div class="vm-strip-hd">
              <span>// 2026 CLOUD WORKSTATION &amp; LIVE DEPLOYMENT TOPOLOGY</span>
              <span>PASSWORDLESS LOOPBACK · FREE AUTO AI</span>
            </div>
            <div class="vm-nodes">
              <div class="vm-node" style="--nd:#38bdf8;">
                <b><i></i>ratan-os-vm</b>
                <span>4c/16GB · :6080 / :8090</span>
              </div>
              <div class="vm-node" style="--nd:#34d399;">
                <b><i></i>pro-16gb</b>
                <span>Super Agent · :8000</span>
              </div>
              <div class="vm-node" style="--nd:#a78bfa;">
                <b><i></i>vajra-16gb</b>
                <span>Op. Vajra · :8080</span>
              </div>
              <div class="vm-node" style="--nd:#fbbf24;">
                <b><i></i>5 Web Apps</b>
                <span>Keyless Gemini Proxy</span>
              </div>
            </div>
          </div>

          <div class="web-strip" style="margin-top:5px;">
            <div><b>Try Live (No Key / No Login):</b> Launch interactive web hubs, dynamic CV &amp; Academy</div>
            <div class="web-links">
              <a href="https://ratan-patel.github.io/ratan_patel_resume.html">Dynamic CV</a>
              <a href="https://ratan-patel.github.io/academy.html">Academy</a>
              <a href="https://ratan-patel.github.io/downloads.html">Downloads</a>
            </div>
          </div>
        </section>
      </div>

      <!-- RIGHT COLUMN -->
      <div class="col-r">
        <!-- RADAR CHART -->
        <section class="rcard tinted">
          <div class="sec-hd" style="--sa:#7c3aed; margin-bottom:2px;">
            <span class="sec-dot"></span><h2>Capability Radar</h2>
            <span class="sec-tag">6 DOMAINS</span>
          </div>
          {radar_svg()}
          <div class="chart-note">Proficiency profile · 10+ yrs field &amp; lab work</div>
        </section>

        <!-- BAR CHART -->
        <section class="rcard">
          <div class="sec-hd" style="--sa:#10b981; margin-bottom:2px;">
            <span class="sec-dot"></span><h2>Tool Ecosystem</h2>
            <span class="sec-tag">SOURCE-VERIFIED</span>
          </div>
          {ecosystem_bars_svg()}
          <div class="chart-note">*Free Agent backend repo private; counts verified from source</div>
        </section>

        <!-- 2026 STANDARDS -->
        <section class="rcard">
          <div class="sec-hd" style="--sa:#d97706;">
            <span class="sec-dot"></span><h2>2026 AI &amp; Security Standards</h2>
          </div>
          <div class="chips">
            <span class="chip">OWASP Top 10:2025</span>
            <span class="chip v">OWASP ASI01–10</span>
            <span class="chip c">MCP 2026-07-28</span>
            <span class="chip g">CycloneDX 1.7 ML-BOM</span>
            <span class="chip c">CBOM &amp; SBOM</span>
            <span class="chip g">FIPS 203/204/205 PQC</span>
            <span class="chip">OpenVEX v0.2</span>
            <span class="chip v">Sigma v2</span>
            <span class="chip">SLSA v1.2</span>
            <span class="chip c">CVSS v4.0 + EPSS</span>
            <span class="chip">CISA KEV</span>
            <span class="chip v">SARIF 2.1.0</span>
            <span class="chip">EU CRA Art. 14</span>
            <span class="chip c">QEMU -sandbox on</span>
            <span class="chip">bubblewrap (bwrap)</span>
          </div>
        </section>

        <!-- DARK WEB OSINT -->
        <section class="rcard osint">
          <div class="sec-hd" style="--sa:#7c3aed;">
            <span class="sec-dot"></span><h2>Dark Web OSINT &amp; CTI</h2>
            <span class="sec-tag">AUTHORIZED</span>
          </div>
          <p class="osint-p">
            <b>Search &amp; CTI:</b> Tor Browser, Ahmia, Haystack, Tor66, Torch, Onion Engine, DeepDarkCTI, Aleph.<br>
            <b>Breach &amp; OPSEC:</b> Have I Been Pwned, DeHashed, LeakOSINT, Library of Leaks, TorCrawl.py, PGP Tools, Tails/Whonix isolation.
          </p>
        </section>

        <!-- EDUCATION & CERTS -->
        <section class="rcard">
          <div class="sec-hd" style="--sa:#0ea5e9;">
            <span class="sec-dot"></span><h2>Education &amp; Credentials</h2>
          </div>
          <div class="edu-item">
            <b>CEH v12 — EC-Council</b>
            <span class="badge-line">ID: ECC92840 · Valid Jul 2024 – Jul 2027</span>
          </div>
          <div class="edu-item">
            <b>MS — Cybersecurity &amp; Info Assurance</b>
            <span>Western Governors University, USA · 2023</span>
          </div>
          <div class="edu-item">
            <b>PGDCA — Computer Applications</b>
            <span>Board of Technical Education, U.P. · 2013 (First Div.)</span>
          </div>
          <div class="edu-item">
            <b>Bug Bounty &amp; Publications</b>
            <span>Synack · Bugcrowd · HackerOne · Cybersecurity &amp; AI Red-Team Course Handbook (CMU MSIS-modelled)</span>
          </div>
        </section>

        <!-- ARSENAL -->
        <section class="rcard" style="flex:1; display:flex; flex-direction:column; justify-content:space-between;">
          <div>
            <div class="sec-hd" style="--sa:#059669;">
              <span class="sec-dot"></span><h2>Core Tools &amp; Labs</h2>
            </div>
            <div class="arsenal">
              <div><b>Offensive &amp; VAPT</b>Metasploit, Nmap, Burp Suite, Nuclei, SQLMap, Caido, BloodHound CE, Wireshark, Aircrack-ng</div>
              <div><b>AI Red-Team &amp; SAST</b>Garak, Promptfoo, PyRIT, DeepTeam, OpenGrep, Syft, Grype, OSV-Scanner, Cosign, Ollama</div>
              <div><b>OS &amp; Virtualization</b>Ratan OS v1.7, Cloud VM v2.9, Kali, Parrot, QEMU/KVM, noVNC, Docker</div>
              <div><b>Blue / Runtime</b>Tetragon, Falco, Lynis, OWASP ZAP, Nessus, OpenVAS, 6 CTF Labs</div>
            </div>
          </div>
          <div style="margin-top:6px; padding-top:4.5px; border-top:0.6px dashed #cbd5e1; font-size:5.95px; color:#475569; font-family:var(--mono); display:flex; justify-content:space-between;">
            <span>UN Volunteer · Immediate Joiner</span>
            <span style="color:#047857; font-weight:700;">EN / HI · Worldwide</span>
          </div>
        </section>
      </div>
    </div>
  </main>

  <!-- FOOTER -->
  <footer class="ftr">
    <span>100% Authorized &amp; Legal Testing (IT Act 2000/2008)<span class="sep">|</span>CEH v12: ECC92840<span class="sep">|</span>Updated Dec 2026</span>
    <span>
      <a href="https://ratan-patel.github.io/ratan_patel_resume.html">Interactive Web CV</a>
      <span class="sep">·</span>
      <a href="https://ratan-patel.github.io/cv.html">3D Showcase</a>
      <span class="sep">·</span>
      <a href="https://wa.me/918700914564">WhatsApp</a>
      <span class="sep">·</span>
      Page 1 / 1
    </span>
  </footer>
</div>
</body>
</html>
"""


def main() -> int:
    portrait_uri = build_clean_portrait_data_uri()
    html = build_html(portrait_uri)
    HTML_SNAPSHOT.write_text(html, encoding="utf-8")

    chrome_path = "/usr/bin/google-chrome"
    exec_path = chrome_path if pathlib.Path(chrome_path).exists() else None

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exec_path, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 794, "height": 1122}, device_scale_factor=3)
        page = context.new_page()
        page.set_content(html, wait_until="load")
        page.emulate_media(media="print")

        # True vector A4 PDF with real clickable hyperlinks & selectable text
        page.pdf(
            path=str(OUT_PDF),
            format="A4",
            print_background=True,
            margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            prefer_css_page_size=True,
        )

        # Crisp high-DPI PNG (2382 x 3366 px)
        page.emulate_media(media="screen")
        page.screenshot(path=str(OUT_PNG), full_page=False, clip={"x": 0, "y": 0, "width": 794, "height": 1122})
        browser.close()

    # Fast WebP preview for cv.html
    with Image.open(OUT_PNG) as im:
        im.save(OUT_WEBP, format="WEBP", quality=88, method=6)
        png_size = im.size

    print(f"Generated PDF : {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")
    print(f"Generated PNG : {OUT_PNG} ({OUT_PNG.stat().st_size:,} bytes, {png_size[0]}x{png_size[1]} px)")
    print(f"Generated WebP: {OUT_WEBP} ({OUT_WEBP.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
