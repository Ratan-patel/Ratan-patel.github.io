#!/usr/bin/env python3
"""
Build the one-page A4 CV of Ratan Kumar Patel  ->  ratan_patel_cv.pdf (+ ratan_patel_cv.png preview)

Design mirrors the 1-page two-column CV (teal accents, 4 stat boxes, GitHub project cards) and adds a
highlighted "Dark Web Analyst & Researcher" band (purple accent) + matching skill chip.

Run:  python3 cv-source/build_cv.py
Deps: reportlab, pillow, pymupdf (for PNG preview)  -- pip install --user reportlab pillow pymupdf
"""
import io
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (Flowable, HRFlowable, Paragraph, Spacer, Table,
                                TableStyle)
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PDF = os.path.join(ROOT, "ratan_patel_cv.pdf")
OUT_PNG = os.path.join(ROOT, "ratan_patel_cv.png")
PHOTO = os.path.join(ROOT, "assets", "ratan_enhanced_photo.png")

# ----------------------------------------------------------------------------- palette
TEAL = colors.HexColor("#0F766E")
TEAL_DARK = colors.HexColor("#134E4A")
TEAL_BG = colors.HexColor("#F0FDFA")
TEAL_BORDER = colors.HexColor("#99F6E4")
INK = colors.HexColor("#111827")
BODY = colors.HexColor("#374151")
MUTED = colors.HexColor("#6B7280")
LINE = colors.HexColor("#E5E7EB")
BOX_BG = colors.HexColor("#F9FAFB")
PURPLE = colors.HexColor("#6D28D9")
PURPLE_BG = colors.HexColor("#F5F3FF")
PURPLE_BORDER = colors.HexColor("#C4B5FD")

FONT = "Helvetica"
FONT_B = "Helvetica-Bold"

PAGE_W, PAGE_H = A4
M_L = M_R = 26
M_T = 18
M_B = 16
CONTENT_W = PAGE_W - M_L - M_R

LEFT_W = 336
COL_GAP = 12
RIGHT_W = CONTENT_W - LEFT_W          # includes COL_GAP as left padding
RIGHT_INNER = RIGHT_W - COL_GAP

# ----------------------------------------------------------------------------- helpers
def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def st(name, **kw):
    base = dict(fontName=FONT, fontSize=8, leading=10.2, textColor=BODY)
    base.update(kw)
    return ParagraphStyle(name, **base)


S_NAME = st("name", fontName=FONT_B, fontSize=21.5, leading=23.5, textColor=INK)
S_TITLE = st("title", fontName=FONT_B, fontSize=10.6, leading=13.2, textColor=TEAL)
S_CONTACT = st("contact", fontSize=8.2, leading=10.6, textColor=MUTED)
S_BADGE = st("badge", fontName=FONT_B, fontSize=7.8, leading=9.2, textColor=colors.white, alignment=TA_CENTER)
S_BADGE_SUB = st("badge_sub", fontSize=6.6, leading=8.2, textColor=MUTED, alignment=TA_RIGHT)
S_STAT_NUM = st("stat_num", fontName=FONT_B, fontSize=14, leading=16, textColor=INK)
S_STAT_CAP = st("stat_cap", fontSize=6.7, leading=8, textColor=MUTED)
S_DW_HEAD = st("dw_head", fontName=FONT_B, fontSize=8.9, leading=10.6, textColor=PURPLE)
S_DW_BODY = st("dw_body", fontSize=7.9, leading=9.7, textColor=BODY)
S_DW_TOOLS = st("dw_tools", fontSize=7.3, leading=9.0, textColor=BODY)
S_BODY = st("body", fontSize=8.7, leading=11.1, textColor=BODY)
S_BULLET = st("bullet", fontSize=8.5, leading=10.9, textColor=BODY, leftIndent=9, bulletIndent=1,
              spaceAfter=1.8)
S_ROLE = st("role", fontName=FONT_B, fontSize=9.9, leading=11.8, textColor=INK)
S_ORG = st("org", fontSize=8.2, leading=10, textColor=MUTED)
S_PILL = st("pill", fontName=FONT_B, fontSize=7.2, leading=8.6, textColor=TEAL, alignment=TA_RIGHT,
            backColor=TEAL_BG, borderColor=TEAL_BORDER, borderWidth=0.5, borderPadding=2.5, borderRadius=3)
S_BOX = st("box", fontSize=8.0, leading=10.2, textColor=BODY)
S_BOX_TITLE = st("box_title", fontName=FONT_B, fontSize=8.3, leading=10.2, textColor=INK)
S_CARD_TITLE = st("card_title", fontName=FONT_B, fontSize=8.9, leading=10.7, textColor=INK)
S_CARD_SUB = st("card_sub", fontName=FONT_B, fontSize=7.7, leading=9.4, textColor=TEAL)
S_CARD_BODY = st("card_body", fontSize=7.5, leading=9.4, textColor=MUTED)
S_CARD_LINK = st("card_link", fontName=FONT_B, fontSize=7.5, leading=9.4, textColor=INK)
S_FOOT = st("foot", fontSize=6.9, leading=8.4, textColor=MUTED, alignment=TA_CENTER)


# ----------------------------------------------------------------------------- custom flowables
class SectionHeader(Flowable):
    """Small filled square + UPPERCASE bold title + hairline underneath."""

    def __init__(self, text, color=TEAL, font_size=9.2, space_before=6, space_after=5):
        super().__init__()
        self.text = text
        self.color = color
        self.fs = font_size
        self.sb = space_before
        self.sa = space_after
        self.h = 14.5

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return availWidth, self.h

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(self.color)
        c.rect(0, self.h - 10.6, 5, 5, stroke=0, fill=1)
        c.setFont(FONT_B, self.fs)
        c.drawString(10.5, self.h - 13.4, self.text.upper())
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(0, 0.3, self.width, 0.3)
        c.restoreState()


class RoundedPhoto(Flowable):
    """Photo clipped to a rounded square with a teal frame."""

    def __init__(self, img_path, size=54, radius=9, border=TEAL, border_w=2.2):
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
        p = c.beginPath()
        p.moveTo(0, r)
        p.lineTo(0, s - r)
        p.curveTo(0, s, 0, s, r, s)
        p.lineTo(s - r, s)
        p.curveTo(s, s, s, s, s, s - r)
        p.lineTo(s, r)
        p.curveTo(s, 0, s, 0, s - r, 0)
        p.lineTo(r, 0)
        p.curveTo(0, 0, 0, 0, 0, r)
        p.close()
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(self.img_path, 0, 0, s, s, preserveAspectRatio=True, anchor="c", mask="auto")
        c.restoreState()
        c.saveState()
        c.setLineWidth(self.border_w)
        c.setStrokeColor(self.border)
        c.roundRect(0, 0, s, s, r, stroke=1, fill=0)
        c.restoreState()


class Chips(Flowable):
    """Flowable that lays out rounded 'chips' (tags) with wrapping."""

    def __init__(self, chips, font_size=7.5, h_pad=5, v_pad=2.8, gap=3.5, line_gap=4):
        super().__init__()
        self.chips = chips           # list of (text, fg, bg, border)
        self.fs = font_size
        self.hp, self.vp, self.gap, self.lg = h_pad, v_pad, gap, line_gap
        self.lines = []

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        self.chip_h = self.fs + 2 * self.vp + 0.6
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
                c.setLineWidth(0.5)
                c.roundRect(x, y, w, self.chip_h, 3.2, stroke=1, fill=1)
                c.setFillColor(fg)
                c.setFont(FONT_B, self.fs)
                c.drawString(x + self.hp, y + self.vp, text)
                x += w + self.gap
            y -= self.chip_h + self.lg


# ----------------------------------------------------------------------------- layout helpers
def P(text, style):
    return Paragraph(esc(text), style)


def PB(text, style):
    return Paragraph(esc(text), style, bulletText="\u2022")


def box(flowables, width, bg=BOX_BG, border=LINE, pad=7):
    t = Table([[flowables]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.5, border),
        ("LEFTPADDING", (0, 0), (-1, -1), pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), pad - 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad - 1),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def role(title, org, date, bullets, width):
    head = Table([[P(title, S_ROLE), P(date, S_PILL)],
                  [P(org, S_ORG), ""]],
                 colWidths=[width - 74, 74])
    head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (0, 0), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0.5),
        ("TOPPADDING", (0, 1), (-1, -1), 0),
    ]))
    out = [head, Spacer(1, 1.5)]
    out += [PB(b, S_BULLET) for b in bullets]
    return out


# ----------------------------------------------------------------------------- content
SUMMARY = ("EC-Council CEH v12-certified Offensive Security Practitioner, AI Red Teamer, Dark Web Researcher "
           "and Technical Trainer with 10+ years in security, including 6+ years of front-line exposure across "
           "VAPT, OWASP Web/API security, red-team adversary emulation, enterprise vulnerability assessment and "
           "dark-web threat intelligence. Creator of RATAN OS, RatanSec (139-tool AI security agent with scope "
           "allow-lists and human-approval gates), and VAJRA v1.0. Proven track record of training 500+ "
           "professionals and students across six offensive cyber lab environments.")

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
                 "credentials, data dumps and threat-actor TTPs.")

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
    from xml.sax.saxutils import escape
    lines = []
    for label, items in DARK_WEB_TOOLS:
        lines.append('<font color="#6D28D9"><b>%s:</b></font> %s'
                     % (escape(label), " · ".join(escape(t) for t in items)))
    return "<br/>".join(lines)

EDU = [
    ("MS — Cybersecurity & Information Assurance", "Western Governors University, USA · 2023"),
    ("Post Graduate Diploma — Computer Applications", "Board of Technical Education, U.P. · 2013"),
]

SKILL_CHIPS = [
    ("AI Security", TEAL, TEAL_BG, TEAL_BORDER),
    ("LLM Red Teaming", TEAL, TEAL_BG, TEAL_BORDER),
    ("Agentic AI Security", TEAL, TEAL_BG, TEAL_BORDER),
    ("Prompt Injection", TEAL, TEAL_BG, TEAL_BORDER),
    ("VAPT", TEAL, TEAL_BG, TEAL_BORDER),
    ("OWASP Top 10", TEAL, TEAL_BG, TEAL_BORDER),
    ("API Security", TEAL, TEAL_BG, TEAL_BORDER),
    ("Red Teaming", TEAL, TEAL_BG, TEAL_BORDER),
    ("Network Pentest", TEAL, TEAL_BG, TEAL_BORDER),
    ("Incident Response", TEAL, TEAL_BG, TEAL_BORDER),
    ("CTF Design", TEAL, TEAL_BG, TEAL_BORDER),
    ("Dark Web Analysis", PURPLE, PURPLE_BG, PURPLE_BORDER),
    ("OSINT / Threat Intel", PURPLE, PURPLE_BG, PURPLE_BORDER),
]

TOOLS = [
    ("Offensive:", "Metasploit · Nmap · Burp Suite · Wireshark · Aircrack-ng · Nuclei · SQLMap"),
    ("Scanners & OS:", "Nessus · OWASP ZAP · Kali Linux · Parrot OS · RATAN OS"),
    ("Virtual Labs:", "VAPT Lab · Exploit Lab · OWASP API Lab · Wireless Lab · CTF Arena · Linux Lab"),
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
    # crisp photo for high-res output (720 px ≈ 650 dpi at print size)
    from PIL import Image as PILImage
    im = PILImage.open(PHOTO).convert("RGB")
    im = im.resize((720, 720), PILImage.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=92, optimize=True)
    photo_bytes = buf.getvalue()
    photo_path = os.path.join(ROOT, "cv-source", "_photo_small.jpg")
    with open(photo_path, "wb") as f:
        f.write(photo_bytes)

    doc = BaseDocTemplate(OUT_PDF, pagesize=A4, leftMargin=M_L, rightMargin=M_R, topMargin=M_T,
                          bottomMargin=M_B, title="Ratan Kumar Patel — CEH v12 | AI Red Team Lead | Dark Web Researcher",
                          author="Ratan Kumar Patel",
                          subject="Cybersecurity Practitioner · AI Red Team Lead & Ethical Hacking Trainer · Dark Web Analyst & Researcher")
    frame = Frame(M_L, M_B, CONTENT_W, PAGE_H - M_T - M_B, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0, id="main")
    doc.addPageTemplates([PageTemplate(id="page", frames=[frame])])

    story = []

    # ---- header: photo | name/title/contact | badge
    name_cell = [
        P("RATAN KUMAR PATEL", S_NAME),
        Spacer(1, 1),
        P("Cybersecurity Practitioner · AI Red Team Lead & Ethical Hacking Trainer", S_TITLE),
        P("Dark Web Analyst & Researcher", S_TITLE),
        Spacer(1, 2.5),
        P("+91 8700914564 | Email: patelratan460@gmail.com | Location: South Extension, New Delhi", S_CONTACT),
        P("Portfolio: ratan-patel.github.io | GitHub: github.com/Ratan-patel | Indian Passport (Valid 2029) · English, Hindi · Immediate Joiner", S_CONTACT),
    ]
    badge = Table([[P("CEH v12 CERTIFIED", S_BADGE)]], colWidths=[98], rowHeights=[15])
    badge.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TEAL),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    badge_cell = [badge, Spacer(1, 2), P("EC-Council Accredited", S_BADGE_SUB)]
    header = Table([[RoundedPhoto(photo_path), name_cell, badge_cell]],
                   colWidths=[62, CONTENT_W - 62 - 104, 104])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (0, 0), "TOP"),
        ("VALIGN", (1, 0), (2, 0), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 8),
        ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("RIGHTPADDING", (2, 0), (2, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (2, 0), (2, 0), 2),
    ]))
    story += [header, Spacer(1, 8), HRFlowable(width="100%", thickness=0.6, color=LINE, spaceAfter=8)]

    # ---- stat boxes
    stats = [("10+ Years", "Security & Training (6+ Front-line)"),
             ("500+", "Professionals & Students Trained"),
             ("139 Tools", "Integrated in RatanSec AI Agent"),
             ("5+ Repos", "Open-Source Security OS & Labs")]
    gap_w = 8
    stat_w = (CONTENT_W - 3 * gap_w) / 4
    row, widths = [], []
    for i, (num, cap) in enumerate(stats):
        row.append([P(num, S_STAT_NUM), P(cap, S_STAT_CAP)])
        widths.append(stat_w)
        if i < 3:
            row.append("")
            widths.append(gap_w)
    stat_t = Table([row], colWidths=widths)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    for i in range(4):
        c = i * 2
        style += [("LINEABOVE", (c, 0), (c, 0), 2.2, TEAL),
                  ("BACKGROUND", (c, 0), (c, 0), colors.white)]
    for i in range(3):
        c = i * 2 + 1
        style += [("LEFTPADDING", (c, 0), (c, 0), 0), ("RIGHTPADDING", (c, 0), (c, 0), 0),
                  ("TOPPADDING", (c, 0), (c, 0), 0), ("BOTTOMPADDING", (c, 0), (c, 0), 0)]
    stat_t.setStyle(TableStyle(style))
    story += [stat_t, Spacer(1, 8)]

    # ---- DARK WEB highlight band (purple)
    dw = Table([[[P(DARK_WEB_HEAD, S_DW_HEAD), Spacer(1, 1.5), P(DARK_WEB_BODY, S_DW_BODY),
                  Spacer(1, 2.5), Paragraph(dark_web_tools_markup(), S_DW_TOOLS)]]],
               colWidths=[CONTENT_W])
    dw.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PURPLE_BG),
        ("LINEBEFORE", (0, 0), (0, 0), 3, PURPLE),
        ("ROUNDEDCORNERS", [3, 3, 3, 3]),
        ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story += [dw, Spacer(1, 4)]

    # ---- two columns
    left = [SectionHeader("Professional Summary", space_before=2),
            P(SUMMARY, S_BODY),
            SectionHeader("Professional Experience")]
    for r in ROLES:
        left += role(r["title"], r["org"], r["date"], r["bullets"], LEFT_W)
        left.append(Spacer(1, 6.5))
    left.pop()  # drop trailing spacer

    right = [SectionHeader("Education", space_before=2)]
    for t, s in EDU:
        right += [P(t, S_BOX_TITLE), P(s, S_BOX), Spacer(1, 3.5)]
    right.append(SectionHeader("Certifications & Bug Bounty"))
    right.append(box([P("CEH v12 — EC-Council", S_BOX_TITLE),
                      P("ECC92840 · Valid Jul 2024 – Jul 2027", S_BOX),
                      Spacer(1, 2),
                      P("Bug Bounty Platforms:", S_BOX_TITLE),
                      P("Synack · Bugcrowd · HackerOne", S_BOX)], RIGHT_INNER))
    right.append(SectionHeader("Core Skills"))
    right.append(Chips(SKILL_CHIPS))
    right.append(SectionHeader("Security Tools & Labs"))
    tools = []
    for k, v in TOOLS:
        tools.append(Paragraph("<b>%s</b> %s" % (esc(k), esc(v)), S_BOX))
    right.append(box(tools, RIGHT_INNER))
    right.append(SectionHeader("Publications & Courses"))
    pubs = []
    for t, d in PUBS:
        pubs += [P(t, S_BOX_TITLE), P(d, S_BOX)]
    right.append(box(pubs, RIGHT_INNER))

    cols = Table([[left, right]], colWidths=[LEFT_W, RIGHT_W])
    cols.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (0, 0), 0), ("RIGHTPADDING", (0, 0), (0, 0), 0),
        ("LEFTPADDING", (1, 0), (1, 0), COL_GAP), ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story += [cols, Spacer(1, 8)]

    # ---- projects row (full width)
    story.append(SectionHeader("Selected Open-Source & Security Projects (GitHub)", space_before=2))
    pgap = 8
    card_w = (CONTENT_W - 2 * pgap) / 3
    prow, pwidths = [], []
    for i, (t, sub, body, link) in enumerate(PROJECTS):
        prow.append(box([P(t, S_CARD_TITLE), P(sub, S_CARD_SUB), Spacer(1, 2), P(body, S_CARD_BODY),
                         Spacer(1, 2.5), P(link, S_CARD_LINK)], card_w, pad=6))
        pwidths.append(card_w)
        if i < 2:
            prow.append("")
            pwidths.append(pgap)
    proj = Table([prow], colWidths=pwidths)
    proj.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story += [proj, Spacer(1, 8),
              HRFlowable(width="100%", thickness=0.6, color=LINE, spaceAfter=3),
              P("Ratan Kumar Patel · Cybersecurity Practitioner · +91 8700914564 · patelratan460@gmail.com · "
                "Portfolio: ratan-patel.github.io · GitHub: github.com/Ratan-patel", S_FOOT)]

    doc.build(story)

    # ---- PNG preview (150 dpi)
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
