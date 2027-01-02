#!/usr/bin/env python3
"""Generate 1200x630 Editorial Riverside share cards (PNG) via headless Chrome."""

from __future__ import annotations

import base64
import datetime
import html
import json
import math
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "images" / "social"
CITY_DIR = ROOT / "assets" / "images" / "city"
STUDIO_DIR = ROOT / "_includes" / "studio"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

COMMON_CSS = """
:root {
  --paper: #fbf7ee;
  --band: #f3ecdd;
  --ink: #222b36;
  --blueprint: #193953;
  --muted: #555b60;
  --accent: #913f2a;
  --line: #bfb5a6;
  --strong: #343c43;
  --display: Baskerville, "Baskerville Old Face", "Iowan Old Style", Georgia, serif;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1200px;
  height: 630px;
  overflow: hidden;
  background: var(--paper);
  color: var(--ink);
  font-family: var(--display);
  -webkit-font-smoothing: antialiased;
}
.card {
  width: 1200px;
  height: 630px;
  padding: 26px;
  background: var(--paper);
  display: flex;
}
.frame {
  flex: 1;
  border: 1.5px solid var(--line);
  position: relative;
  display: flex;
  background: var(--paper);
}
/* Subtle corner ticks */
.frame::before, .frame::after {
  content: "";
  position: absolute;
  inset: 5px;
  border: 0.75px solid rgba(191, 181, 166, 0.55);
  pointer-events: none;
}
.eyebrow-row {
  display: flex;
  align-items: center;
  gap: 14px;
}
.eyebrow-rule {
  width: 34px;
  height: 2px;
  background: var(--accent);
  flex-shrink: 0;
}
.eyebrow {
  font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
  font-size: 13.5px;
  font-weight: 700;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--accent);
}
.monogram {
  width: 38px;
  height: 38px;
  border: 1.4px solid var(--accent);
  border-radius: 50%;
  display: inline-grid;
  place-items: center;
  color: var(--accent);
  font: italic 23px/1 var(--display);
  letter-spacing: -2.5px;
  padding-right: 3px;
  flex-shrink: 0;
}
.footer-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}
.byline {
  display: flex;
  align-items: center;
  gap: 13px;
}
.author-name {
  font-size: 23px;
  letter-spacing: -0.02em;
  color: var(--ink);
}
.domain {
  font-size: 20px;
  font-style: italic;
  color: var(--muted);
}
"""


def img_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    mime = "image/webp" if path.suffix == ".webp" else "image/png"
    return f"data:{mime};base64,{b64}"


def extract_studio_diagram(slug: str) -> str:
    """Extract the inner illustration <g transform='translate(13 178)...'> from a studio SVG."""
    svg_text = (STUDIO_DIR / f"{slug}.svg").read_text(encoding="utf-8")
    start_marker = '<g transform="translate(13 178) scale(.995 1)">'
    end_marker = '<text x="58" y="469"'
    start = svg_text.find(start_marker)
    end = svg_text.find(end_marker, start)
    if start == -1 or end == -1:
        raise ValueError(f"Could not extract diagram group from {slug}.svg")
    diagram_group = svg_text[start:end].strip()
    diagram_group = diagram_group.replace(
        start_marker,
        '<g transform="translate(16 14) scale(.995 1)">',
        1,
    )
    return f"""
    <svg viewBox="0 0 920 258" width="100%" height="100%" fill="none" stroke-linejoin="round" stroke-linecap="round"
         style="font-family: Baskerville, 'Baskerville Old Face', Georgia, serif;">
      <defs>
        <pattern id="bp-grid" width="22" height="22" patternUnits="userSpaceOnUse">
          <path d="M22 0H0V22" stroke="#193953" stroke-width="0.85" fill="none" />
        </pattern>
      </defs>
      <rect x="0" y="0" width="920" height="258" fill="url(#bp-grid)" opacity="0.11"/>
      {diagram_group}
    </svg>
    """


def build_general_studio_easel_overlay() -> str:
    """Render a general quantitative & interactive studio blueprint inside studio.webp's easel."""
    # Left/right ruler tick marks matching _includes/studio/seatdata.svg
    left_ticks = "\n".join(
        f'<path d="M1 {y}h{9 if (y - 56) % 110 == 0 else 4}" stroke="#193953" stroke-width="1" opacity=".7"/>'
        for y in range(56, 475, 22)
    )
    right_ticks = "\n".join(
        f'<path d="M-1 {y}h{-9 if (y - 56) % 110 == 0 else -4}" stroke="#193953" stroke-width="1" opacity=".7"/>'
        for y in range(56, 475, 22)
    )

    # Smooth slightly right-skewed empirical distribution curve computed analytically
    def dist_y(x: float) -> float:
        # Skewed bell peaking around x=182 above baseline y=336
        t = (x - 182.0) / (44.0 if x >= 182.0 else 36.0)
        return 336.0 - 110.0 * math.exp(-0.5 * t * t)

    xs = [76 + i * 2 for i in range(114)]  # 76..302
    curve_pts = " ".join(f"{x:.1f},{dist_y(x):.1f}" for x in xs)
    iqr_xs = [x for x in xs if 146 <= x <= 226]
    iqr_poly = (
        f"M{iqr_xs[0]:.1f},336.0 "
        + " ".join(f"L{x:.1f},{dist_y(x):.1f}" for x in iqr_xs)
        + f" L{iqr_xs[-1]:.1f},336.0 Z"
    )
    med_x = 182.0
    med_top = dist_y(med_x)

    # Logistic curve for interactive model panel (x=652..856, y=216..304)
    def model_y(x: float) -> float:
        u = (x - 754.0) / 36.0
        return 304.0 - 84.0 / (1.0 + math.exp(-u))

    m_xs = [652 + i * 3 for i in range(69)]  # 652..856
    model_pts = " ".join(f"{x:.1f},{model_y(x):.1f}" for x in m_xs)
    ctrl_x = 768.0
    ctrl_y = model_y(ctrl_x)

    svg = f"""<svg viewBox="0 0 940 530" aria-hidden="true" preserveAspectRatio="none" fill="none" stroke-linejoin="round" stroke-linecap="round" style="width:100%;height:100%;display:block;font-family:Baskerville,'Baskerville Old Face',Georgia,serif;">
<defs>
  <pattern id="grid-general-studio" width="22" height="22" patternUnits="userSpaceOnUse">
    <path d="M22 0H0V22" stroke="#193953" stroke-width="0.9" fill="none"/>
  </pattern>
</defs>
<rect x="30" y="34" width="880" height="462" fill="url(#grid-general-studio)" opacity=".16"/>
<path d="M30 34H910V496H30Z" stroke="#193953" stroke-width="1.35" opacity=".7"/>
<g transform="translate(30 34)"><path d="M-9 0H9 M0 -9V9" stroke="#193953" stroke-width="1" opacity=".7"/></g>
<g transform="translate(910 34)"><path d="M-9 0H9 M0 -9V9" stroke="#193953" stroke-width="1" opacity=".7"/></g>
<g transform="translate(30 496)"><path d="M-9 0H9 M0 -9V9" stroke="#193953" stroke-width="1" opacity=".7"/></g>
<g transform="translate(910 496)"><path d="M-9 0H9 M0 -9V9" stroke="#193953" stroke-width="1" opacity=".7"/></g>
<g transform="translate(30 0)">{left_ticks}</g>
<g transform="translate(910 0)">{right_ticks}</g>

<path d="M46 138H895 M46 419H895" stroke="#193953" stroke-width="1" opacity=".7"/>
<text x="56" y="106" font-size="54" letter-spacing="-1.5" fill="#193953">Models, data &amp; prototypes</text>

<g transform="translate(0 -12)">
<!-- Vertical column separators -->
<path d="M329 188V396 M612 188V396" stroke="#193953" stroke-width="1" opacity=".5"/>

<!-- Column 1: Empirical analysis -->
<g>
  <path d="{iqr_poly}" fill="#ffe7bd" opacity=".9"/>
  <path d="M146 {dist_y(146):.1f}V336 M226 {dist_y(226):.1f}V336" stroke="#193953" stroke-width="1.2" opacity=".45"/>
  <path d="M198 202V336" stroke="#193953" stroke-width="1.5" stroke-dasharray="5 5" opacity=".72"/>
  <polyline points="{curve_pts}" stroke="#193953" stroke-width="2.6" fill="none"/>
  <path d="M72 336H304" stroke="#193953" stroke-width="2"/>
  <path d="M72 336v10 M118 336v6 M165 336v6 M211 336v6 M258 336v6 M304 336v10" stroke="#193953" stroke-width="1.2" opacity=".75"/>
  <path d="M{med_x:.1f} {med_top - 14:.1f}V336" stroke="#933c24" stroke-width="2.6"/>
  <circle cx="{med_x:.1f}" cy="{med_top:.1f}" r="7" fill="#933c24"/>
  <text x="188" y="388" font-size="25" text-anchor="middle" fill="#193953">Empirical analysis</text>
</g>

<!-- Column 2: Data tools -->
<g>
  <!-- Input table -->
  <rect x="356" y="216" width="78" height="114" fill="#fffaf0" stroke="#193953" stroke-width="2.1"/>
  <rect x="356" y="216" width="78" height="22" fill="#ffe7bd" stroke="#193953" stroke-width="1.7"/>
  <path d="M356 261H434 M356 284H434 M356 307H434" stroke="#193953" stroke-width="1.1" opacity=".7"/>
  <path d="M366 227H402 M366 249H418 M366 272H406 M366 295H421 M366 318H396" stroke="#193953" stroke-width="2" opacity=".8"/>

  <!-- Output structured grid -->
  <rect x="504" y="216" width="84" height="114" fill="#fffaf0" stroke="#193953" stroke-width="2.1"/>
  <rect x="504" y="216" width="84" height="22" fill="#ffe7bd" stroke="#193953" stroke-width="1.7"/>
  <path d="M532 216V330 M560 216V330" stroke="#193953" stroke-width="1.1" opacity=".55"/>
  <path d="M504 261H588 M504 284H588 M504 307H588" stroke="#193953" stroke-width="1.1" opacity=".7"/>
  <path d="M512 249H524 M540 249H552 M568 249H580" stroke="#193953" stroke-width="2" opacity=".8"/>
  <path d="M512 272H524 M540 272H552 M568 272H580" stroke="#193953" stroke-width="2" opacity=".8"/>
  <path d="M512 295H524 M540 295H552 M568 295H580" stroke="#193953" stroke-width="2" opacity=".8"/>
  <path d="M512 318H524 M540 318H552 M568 318H580" stroke="#193953" stroke-width="2" opacity=".8"/>

  <!-- Pipeline routing connectors -->
  <path d="M434 249H504 M434 272C469 272 469 295 504 295 M434 295C469 295 469 272 504 272" stroke="#933c24" stroke-width="2.3" fill="none"/>
  <path d="M434 318H504" stroke="#933c24" stroke-width="1.9" stroke-dasharray="4 4"/>
  <circle cx="434" cy="249" r="3.2" fill="#933c24"/>
  <circle cx="504" cy="249" r="3.2" fill="#933c24"/>
  <circle cx="434" cy="272" r="3.2" fill="#933c24"/>
  <circle cx="504" cy="272" r="3.2" fill="#933c24"/>
  <circle cx="434" cy="295" r="3.2" fill="#933c24"/>
  <circle cx="504" cy="295" r="3.2" fill="#933c24"/>
  <circle cx="434" cy="318" r="3.2" fill="#933c24"/>
  <circle cx="504" cy="318" r="3.2" fill="#933c24"/>
  <text x="470" y="388" font-size="25" text-anchor="middle" fill="#193953">Data tools</text>
</g>

<!-- Column 3: Interactive models -->
<g>
  <rect x="646" y="206" width="216" height="106" fill="#ffe7bd" opacity=".28"/>
  <path d="M646 232H862 M646 259H862 M646 286H862 M700 206V312 M754 206V312 M808 206V312" stroke="#193953" stroke-width="0.9" opacity=".28"/>
  <path d="M646 206V312H862" stroke="#193953" stroke-width="2.1"/>
  <polyline points="{model_pts}" stroke="#193953" stroke-width="2.6" fill="none"/>
  <path d="M{ctrl_x:.1f} {ctrl_y:.1f}V312 M646 {ctrl_y:.1f}H{ctrl_x:.1f}" stroke="#933c24" stroke-width="1.5" stroke-dasharray="4 4" opacity=".85"/>
  <circle cx="{ctrl_x:.1f}" cy="{ctrl_y:.1f}" r="7" fill="#933c24"/>
  <!-- Interactive parameter slider -->
  <path d="M652 336v12 M856 336v12 M652 342H856" stroke="#193953" stroke-width="2.1"/>
  <path d="M652 342H{ctrl_x:.1f}" stroke="#933c24" stroke-width="3.2"/>
  <circle cx="{ctrl_x:.1f}" cy="342" r="7.5" fill="#ffe7bd" stroke="#933c24" stroke-width="2.6"/>
  <text x="754" y="388" font-size="25" text-anchor="middle" fill="#193953">Interactive models</text>
</g>
</g>

<!-- Footer inside drafting sheet -->
<text x="58" y="469" font-size="25" font-style="italic" fill="#193953">Selected work and open tools</text>
</svg>"""
    return f'<div class="studio-board">{svg}</div>'


def build_studio_easel_overlay(slug: str = "seatdata") -> str:
    """Render a studio SVG print inside the exact easel coordinates of studio.webp."""
    svg_text = (STUDIO_DIR / f"{slug}.svg").read_text(encoding="utf-8")
    # Remove the mobile .mini group and the interactive "View project" text + arrow.
    svg_text = re.sub(r'<g class="mini">.*?</g>\s*</svg>', "</svg>", svg_text, flags=re.S)
    svg_text = re.sub(r'<text x="658" y="469"[^>]*>View project</text>\s*', "", svg_text)
    svg_text = re.sub(r'<g transform="translate\(845 458\) ">.*?</g>', "", svg_text, flags=re.S)
    # Give the SVG explicit sizing and Baskerville font so headless Chrome matches the live site.
    svg_text = svg_text.replace(
        "<svg ",
        '<svg style="width:100%;height:100%;display:block;font-family:Baskerville,\'Baskerville Old Face\',Georgia,serif;" ',
        1,
    )
    return f'<div class="studio-board">{svg_text}</div>'


def _load_top_writing_issues() -> list[dict]:
    """Load the top 3 writing entries ordered the same way as _layouts/writing.html."""
    ruby_script = (
        'require "yaml"; require "date"; require "json"; '
        'items = YAML.safe_load_file("_data/writing.yml", permitted_classes: [Date]); '
        'first = items.select { |p| p["kind"] == "Essay" }.max_by { |p| p["date"] } || items.first; '
        'ordered = [first] + items.reject { |p| p["url"] == first["url"] }; '
        'puts JSON.generate(ordered.first(3).map { |p| p.merge("date" => p["date"].to_s) })'
    )
    raw = subprocess.check_output(["ruby", "-e", ruby_script], cwd=ROOT, text=True)
    return json.loads(raw)


def _render_headline_svg(
    lines_str: str | None,
    title: str,
    x: float,
    y: float,
    width: float,
    height: float,
    base_size: float,
) -> str:
    headline = lines_str or title
    if headline.replace("|", " ") != title:
        headline = title
    lines = headline.split("|")
    longest = max(1, max(len(line) for line in lines))
    max_width = width * 2.28 / longest
    size = min(height / len(lines), base_size, max_width)
    center = (len(lines) - 1) / 2.0
    threshold = width * 0.88
    parts = []
    for idx, line in enumerate(lines):
        offset = ((idx - center) * 1.03 + 0.31) * size + y
        length = len(line) * size * 0.47
        adj = f' textLength="{width:g}" lengthAdjust="spacingAndGlyphs"' if length > threshold else ""
        parts.append(
            f'<text x="{x:g}" y="{offset:.2f}" font-size="{size:.2f}" class="headline"{adj}>{html.escape(line)}</text>'
        )
    return "\n  ".join(parts)


def _format_pub_date(iso_date: str) -> str:
    dt = datetime.date.fromisoformat(iso_date)
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def _column_lines(
    x: float,
    y_start: float,
    width: float,
    line_specs: list[tuple[float, float]],
    step: float = 12.2,
    stroke_w: float = 2.1,
    opacity: float = 0.62,
) -> str:
    """Render newspaper body lines as (start_frac, end_frac) pairs."""
    paths = []
    for i, (sf, ef) in enumerate(line_specs):
        y = y_start + i * step
        x1 = x + width * sf
        x2 = x + width * ef
        paths.append(
            f'<path d="M{x1:.1f} {y:.1f}H{x2:.1f}" stroke="currentColor" stroke-width="{stroke_w}" opacity="{opacity}"/>'
        )
    return "\n  ".join(paths)


def build_broadsheet_newsstand_overlay() -> str:
    """Render timeless Limiting Factors broadsheet covers onto the 3 poster slots of square.webp."""
    engravings_uri = img_data_uri(CITY_DIR / "engravings.webp")

    def engraving(idx: int) -> str:
        left = (idx % 2) * 887 + 6
        top = (idx // 2) * 444 + 6
        return f'<image href="{engravings_uri}" x="-{left}" y="-{top}" width="1774" height="887"/>'

    col1 = _column_lines(
        22,
        359,
        142,
        [
            (0.31, 1.0),
            (0.31, 0.96),
            (0.31, 1.0),
            (0.0, 0.98),
            (0.0, 0.94),
            (0.0, 0.72),
            (0.0, 0.0),
            (0.09, 1.0),
            (0.0, 0.97),
            (0.0, 0.88),
        ],
    )
    col2 = _column_lines(
        195,
        359,
        142,
        [
            (0.0, 1.0),
            (0.0, 0.95),
            (0.0, 0.99),
            (0.0, 0.84),
            (0.0, 0.0),
            (0.09, 0.98),
            (0.0, 1.0),
            (0.0, 0.96),
            (0.0, 0.92),
            (0.0, 0.65),
        ],
    )
    col3 = _column_lines(
        368,
        359,
        142,
        [
            (0.0, 0.97),
            (0.0, 1.0),
            (0.0, 0.93),
            (0.0, 0.98),
            (0.0, 0.68),
            (0.0, 0.0),
            (0.09, 0.99),
            (0.0, 0.96),
            (0.0, 1.0),
            (0.0, 0.82),
        ],
    )

    slot0 = f"""<div class="paper" data-slot="0"><svg viewBox="0 0 532 528" preserveAspectRatio="none" text-anchor="middle" aria-hidden="true">
  <text x="266" y="67" font-size="67" class="masthead" lengthAdjust="spacingAndGlyphs" textLength="485">Limiting Factors</text>
  <path d="M22 89H510" stroke="currentColor" stroke-width="3.6" fill="none"/>
  <path d="M22 94H510" stroke="currentColor" stroke-width="1.2" fill="none"/>
  <text x="23" y="119" font-size="23" font-style="italic" text-anchor="start">Israel Fulton</text>
  <text x="509" y="119" font-size="22" text-anchor="end">Essays &amp; Notes</text>
  <path fill="#963f26" d="M266 101l6 9-6 9-6-9Z"/>
  <path d="M22 129H510" stroke="currentColor" stroke-width="1.6" fill="none"/>
  <svg x="22" y="144" width="488" height="192" viewBox="0 0 875 431" overflow="hidden" preserveAspectRatio="none">{engraving(3)}</svg>
  <rect x="22" y="144" width="488" height="192" stroke="currentColor" fill="none" stroke-width="1.3"/>
  <!-- Column rules -->
  <path d="M180 353V475M352 353V475" stroke="currentColor" stroke-width="1" opacity=".48"/>
  <!-- Ornate terracotta drop cap -->
  <rect x="22" y="354" width="35" height="33" fill="none" stroke="#963f26" stroke-width="1.5"/>
  <text x="39.5" y="381" font-size="30" font-weight="700" fill="#963f26">L</text>
  {col1}
  {col2}
  {col3}
  <path d="M22 494H246M286 494H510" stroke="currentColor" stroke-width="1.6" fill="none"/>
  <path fill="#963f26" d="M266 485l6 9-6 9-6-9Z"/>
</svg></div>"""

    def small_broadsheet(slot: int, eng_idx: int) -> str:
        c1 = _column_lines(
            18,
            298,
            168,
            [
                (0.0, 0.98),
                (0.0, 1.0),
                (0.0, 0.95),
                (0.0, 0.89),
                (0.0, 0.66),
                (0.0, 0.0),
                (0.09, 1.0),
                (0.0, 0.96),
                (0.0, 0.93),
                (0.0, 0.78),
            ],
            step=14.6,
            stroke_w=2.4,
            opacity=0.62,
        )
        c2 = _column_lines(
            214,
            298,
            168,
            [
                (0.0, 1.0),
                (0.0, 0.94),
                (0.0, 0.97),
                (0.0, 0.72),
                (0.0, 0.0),
                (0.09, 0.96),
                (0.0, 1.0),
                (0.0, 0.95),
                (0.0, 0.91),
                (0.0, 0.61),
            ],
            step=14.6,
            stroke_w=2.4,
            opacity=0.62,
        )
        return f"""<div class="paper" data-slot="{slot}"><svg viewBox="0 0 400 500" preserveAspectRatio="none" text-anchor="middle" aria-hidden="true">
  <text x="200" y="51" font-size="51" class="masthead" lengthAdjust="spacingAndGlyphs" textLength="361">Limiting Factors</text>
  <path d="M18 70H382" stroke="currentColor" stroke-width="3.1" fill="none"/>
  <path d="M18 75H382" stroke="currentColor" stroke-width="1.3" fill="none"/>
  <svg x="18" y="90" width="364" height="166" viewBox="0 0 875 431" overflow="hidden" preserveAspectRatio="none">{engraving(eng_idx)}</svg>
  <rect x="18" y="90" width="364" height="166" stroke="currentColor" fill="none" stroke-width="1.3"/>
  <!-- Mini lead bar / subhead rule -->
  <path d="M18 274H186M214 274H382" stroke="currentColor" stroke-width="4.2" opacity=".82"/>
  <path d="M18 283H126M214 283H334" stroke="#963f26" stroke-width="2.1" opacity=".85"/>
  <path d="M200 272V441" stroke="currentColor" stroke-width="1" opacity=".48"/>
  {c1}
  {c2}
  <path d="M18 465H106M294 465H382" stroke="currentColor" stroke-width="1.6" fill="none"/>
  <text x="200" y="475" font-size="28" font-style="italic">Israel Fulton</text>
</svg></div>"""

    return "\n".join([slot0, small_broadsheet(1, 0), small_broadsheet(2, 1)])


def build_newsstand_overlay() -> str:
    """Render the top 3 Limiting Factors covers onto the 3 poster slots of square.webp."""
    issues = _load_top_writing_issues()
    engravings_uri = img_data_uri(CITY_DIR / "engravings.webp")
    overlays = []
    for slot, piece in enumerate(issues):
        if piece.get("illustration"):
            art_path = ROOT / piece["illustration"].lstrip("/")
            art_uri = img_data_uri(art_path)
            artwork = f'<image href="{art_uri}" width="875" height="431" preserveAspectRatio="xMidYMin slice"/>'
        else:
            art_idx = int(piece.get("engraving", 3))
            left = (art_idx % 2) * 887 + 6
            top = (art_idx // 2) * 444 + 6
            artwork = f'<image href="{engravings_uri}" x="-{left}" y="-{top}" width="1774" height="887"/>'

        pub = html.escape(piece["publication"])
        pubdate = html.escape(_format_pub_date(piece["date"]))

        if slot == 0:
            headline_svg = _render_headline_svg(piece.get("lead"), piece["title"], 266, 177, 484, 82, 41)
            svg = f"""<svg viewBox="0 0 532 528" preserveAspectRatio="none" text-anchor="middle" aria-hidden="true">
  <text x="266" y="67" font-size="67" class="masthead" lengthAdjust="spacingAndGlyphs" textLength="485">{pub}</text>
  <path d="M22 89H510" stroke="currentColor" stroke-width="3.6" fill="none"/>
  <path d="M22 94H510" stroke="currentColor" stroke-width="1.2" fill="none"/>
  <text x="23" y="119" font-size="23" font-style="italic" text-anchor="start">Israel Fulton</text>
  <text x="509" y="119" font-size="22" text-anchor="end">{pubdate}</text>
  <path fill="#963f26" d="M266 101l6 9-6 9-6-9Z"/>
  <path d="M22 129H510" stroke="currentColor" stroke-width="1.6" fill="none"/>
  {headline_svg}
  <svg x="22" y="229" width="488" height="233" viewBox="0 0 875 431" overflow="hidden" preserveAspectRatio="none">{artwork}</svg>
  <rect x="22" y="229" width="488" height="233" stroke="currentColor" fill="none" stroke-width="1.3"/>
  <path d="M22 494H246M286 494H510" stroke="currentColor" stroke-width="1.6" fill="none"/>
  <path fill="#963f26" d="M266 485l6 9-6 9-6-9Z"/>
</svg>"""
        else:
            headline_svg = _render_headline_svg(piece.get("small"), piece["title"], 200, 372, 360, 139, 43)
            svg = f"""<svg viewBox="0 0 400 500" preserveAspectRatio="none" text-anchor="middle" aria-hidden="true">
  <text x="200" y="51" font-size="51" class="masthead" lengthAdjust="spacingAndGlyphs" textLength="361">{pub}</text>
  <path d="M18 70H382" stroke="currentColor" stroke-width="3.1" fill="none"/>
  <path d="M18 75H382" stroke="currentColor" stroke-width="1.3" fill="none"/>
  <text x="200" y="102" font-size="24">{pubdate}</text>
  <svg x="18" y="116" width="364" height="175" viewBox="0 0 875 431" overflow="hidden" preserveAspectRatio="none">{artwork}</svg>
  <rect x="18" y="116" width="364" height="175" stroke="currentColor" fill="none" stroke-width="1.3"/>
  {headline_svg}
  <path d="M18 465H106M294 465H382" stroke="currentColor" stroke-width="1.6" fill="none"/>
  <text x="200" y="475" font-size="28" font-style="italic">Israel Fulton</text>
</svg>"""
        overlays.append(f'<div class="paper" data-slot="{slot}">{svg}</div>')
    return "\n".join(overlays)


def build_contact_board_overlay() -> str:
    """Render email and profile links inside the gilded notice board of concourse.webp."""
    diamond = '<svg viewBox="0 0 12 12" width="5" height="7" aria-hidden="true"><path fill="currentColor" d="M6 0 11 6 6 12 1 6Z"/></svg>'
    arrow = '<svg viewBox="0 0 17 14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M3 12 14 1 M4 1H14V11"/></svg>'
    labels = ["LinkedIn", "X", "GitHub", "Limiting Factors"]
    links_html = "".join(f'<span class="board-link">{html.escape(label)}{arrow}</span>' for label in labels)
    return f"""<div class="contact-panel">
  <div class="board">
    <div class="board-label"><span class="board-line"></span>{diamond}<span>Email</span>{diamond}<span class="board-line"></span></div>
    <div class="board-email">israeljfulton@gmail.com</div>
    <div class="board-rule"></div>
    <div class="board-profiles">{links_html}</div>
  </div>
</div>"""


def render_page_card(
    *,
    eyebrow: str,
    title: str,
    subtitle: str,
    domain_text: str,
    scene_file: str,
    natural_w: int,
    natural_h: int,
    stage_top: int,
    overlay_html: str = "",
    show_author: bool = True,
) -> str:
    uri = img_data_uri(CITY_DIR / scene_file)
    stage_h = 1116 * natural_h / natural_w

    if show_author:
        sig_html = (
            '<div class="sig">'
            '<span class="monogram">IF</span>'
            '<div class="sig-stack">'
            '<span class="author-name">Israel Fulton</span>'
            f'<span class="domain">{html.escape(domain_text)}</span>'
            "</div>"
            "</div>"
        )
    else:
        sig_html = (
            '<div class="sig">'
            '<span class="monogram">IF</span>'
            f'<span class="domain domain-lg">{html.escape(domain_text)}</span>'
            "</div>"
        )

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
{COMMON_CSS}
.card {{
  padding: 20px 24px;
}}
.page-frame {{
  flex-direction: column;
  justify-content: space-between;
  padding: 16px 18px 14px 18px;
  gap: 14px;
}}
.pano-wrap {{
  width: 1116px;
  height: 422px;
  overflow: hidden;
  border: 1.25px solid var(--strong);
  position: relative;
  background: var(--band);
  flex-shrink: 0;
}}
.pano-stage {{
  position: relative;
  width: 1116px;
  height: {stage_h:.2f}px;
  top: {stage_top}px;
}}
.pano-stage > img {{
  display: block;
  width: 100%;
  height: 100%;
}}
/* Projects easel overlay */
.studio-board {{
  position: absolute;
  left: 8.43%;
  top: 14.55%;
  width: 50.31%;
  height: 62.61%;
  color: #193953;
}}
/* Writing newsstand overlays */
.paper {{
  position: absolute;
  display: block;
  mix-blend-mode: multiply;
  color: #162b3b;
}}
.paper[data-slot="0"] {{ left: 32.68%; top: 14.78%; width: 28.9%; height: 62.77%; }}
.paper[data-slot="1"] {{ left: 64.78%; top: 39.5%; width: 14%; height: 38%; }}
.paper[data-slot="2"] {{ left: 80.86%; top: 39.5%; width: 13.28%; height: 38%; }}
.paper > svg {{
  display: block;
  width: 100%;
  height: 100%;
  fill: currentColor;
  font-family: var(--display);
}}
.paper .masthead, .paper .headline {{ font-weight: 700; letter-spacing: -0.03em; }}
.paper .masthead {{ letter-spacing: -0.053em; }}
/* Contact directory board overlay */
.contact-panel {{
  position: absolute;
  left: 5.93%;
  top: 24.8%;
  width: 49.54%;
  height: 51.65%;
  z-index: 2;
}}
.board {{
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  color: #fff3d7;
  padding: 0 18px;
}}
.board-label {{
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #f1c179;
  text-transform: uppercase;
  font-size: 16px;
  line-height: 1.2;
  letter-spacing: 0.22em;
}}
.board-label span:nth-of-type(2) {{ padding-left: 0.2em; }}
.board-line {{ width: 64px; height: 1px; background: currentColor; opacity: 0.7; }}
.board-email {{
  font-size: 40px;
  line-height: 1.2;
  letter-spacing: -0.025em;
  white-space: nowrap;
  margin-top: 10px;
  color: #fff3d7;
}}
.board-rule {{
  width: 84%;
  border-top: 1px solid rgba(240, 197, 132, 0.57);
  margin: 22px auto 16px;
}}
.board-profiles {{
  width: 86%;
  display: flex;
  align-items: center;
  justify-content: space-between;
}}
.board-link {{
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 19.5px;
  letter-spacing: -0.015em;
  white-space: nowrap;
  color: #fff3d7;
}}
.board-link svg {{
  width: 13px;
  height: 11px;
  color: #f1c179;
  flex-shrink: 0;
}}
/* Bottom editorial strip */
.editorial-bar {{
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
  padding: 2px 6px 0 6px;
}}
.editorial-copy {{
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}}
.editorial-bar .eyebrow-row {{ gap: 12px; margin-bottom: 2px; }}
.editorial-bar .eyebrow-rule {{ width: 28px; }}
.editorial-bar .eyebrow {{ font-size: 12.5px; letter-spacing: 0.2em; }}
h1 {{
  font-size: 38px;
  font-weight: 400;
  line-height: 1.06;
  letter-spacing: -0.025em;
  color: var(--ink);
}}
.subtitle {{
  font-size: 19.5px;
  line-height: 1.3;
  color: var(--muted);
}}
.sig {{
  display: flex;
  align-items: center;
  gap: 14px;
  flex-shrink: 0;
  padding-left: 24px;
  border-left: 1px solid var(--line);
}}
.sig .monogram {{
  width: 42px;
  height: 42px;
  font-size: 25px;
}}
.sig-stack {{
  display: flex;
  flex-direction: column;
  gap: 2px;
}}
.sig .author-name {{
  font-size: 21px;
  line-height: 1.15;
  color: var(--ink);
}}
.sig .domain {{
  font-size: 17.5px;
  line-height: 1.15;
  font-style: italic;
  color: var(--muted);
}}
.sig .domain-lg {{
  font-size: 20px;
}}
</style>
</head>
<body>
  <div class="card">
    <div class="frame page-frame">
      <div class="pano-wrap">
        <div class="pano-stage">
          <img src="{uri}" alt="">
          {overlay_html}
        </div>
      </div>
      <div class="editorial-bar">
        <div class="editorial-copy">
          <div class="eyebrow-row">
            <span class="eyebrow-rule"></span>
            <span class="eyebrow">{html.escape(eyebrow)}</span>
          </div>
          <h1>{html.escape(title)}</h1>
          <p class="subtitle">{html.escape(subtitle)}</p>
        </div>
        {sig_html}
      </div>
    </div>
  </div>
</body>
</html>
"""


def render_project_card(
    *,
    slug: str,
    eyebrow: str,
    meta_right: str,
    title: str,
    title_size: int = 43,
) -> str:
    diagram_svg = extract_studio_diagram(slug)
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
{COMMON_CSS}
.project-frame {{
  flex-direction: column;
  justify-content: space-between;
  padding: 32px 44px 26px 44px;
  gap: 16px;
}}
.top-meta {{
  display: flex;
  align-items: center;
  justify-content: space-between;
}}
.meta-right {{
  font-size: 20px;
  font-style: italic;
  color: var(--muted);
}}
h1 {{
  font-size: {title_size}px;
  font-weight: 400;
  line-height: 1.13;
  letter-spacing: -0.022em;
  color: var(--ink);
  max-width: 1040px;
}}
.blueprint-box {{
  flex: 1;
  min-height: 0;
  border: 1.25px solid rgba(25, 57, 83, 0.55);
  background: #f7f1e3;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 16px;
}}
/* Drafting crosshairs on the four corners of the blueprint box */
.xhair {{
  position: absolute;
  width: 14px;
  height: 14px;
  pointer-events: none;
}}
.xhair::before, .xhair::after {{
  content: "";
  position: absolute;
  background: rgba(25, 57, 83, 0.65);
}}
.xhair::before {{ left: 0; right: 0; top: 6.5px; height: 1px; }}
.xhair::after {{ top: 0; bottom: 0; left: 6.5px; width: 1px; }}
.xhair.tl {{ top: -7px; left: -7px; }}
.xhair.tr {{ top: -7px; right: -7px; }}
.xhair.bl {{ bottom: -7px; left: -7px; }}
.xhair.br {{ bottom: -7px; right: -7px; }}
.footer-bar {{
  padding-top: 14px;
}}
</style>
</head>
<body>
  <div class="card">
    <div class="frame project-frame">
      <div class="top-meta">
        <div class="eyebrow-row">
          <span class="eyebrow-rule"></span>
          <span class="eyebrow">{html.escape(eyebrow)}</span>
        </div>
        <span class="meta-right">{html.escape(meta_right)}</span>
      </div>
      <h1>{"<br>".join(html.escape(line) for line in title.splitlines())}</h1>
      <div class="blueprint-box">
        <span class="xhair tl"></span>
        <span class="xhair tr"></span>
        <span class="xhair bl"></span>
        <span class="xhair br"></span>
        {diagram_svg}
      </div>
      <div class="footer-bar">
        <div class="byline">
          <span class="monogram">IF</span>
          <span class="author-name">Israel Fulton</span>
        </div>
        <span class="domain">israelfulton.com</span>
      </div>
    </div>
  </div>
</body>
</html>
"""


CARDS = [
    (
        "home",
        lambda: render_page_card(
            eyebrow="Washington, D.C.",
            title="Israel Fulton",
            subtitle="Economics, institutions, and technology. Research, essays, and projects.",
            domain_text="israelfulton.com",
            scene_file="bridge.webp",
            natural_w=1752,
            natural_h=898,
            stage_top=-64,
            show_author=False,
        ),
    ),
    (
        "about",
        lambda: render_page_card(
            eyebrow="About",
            title="Israel Fulton",
            subtitle="Economic consultant in Washington, D.C., writing on markets, policy, and new technology.",
            domain_text="israelfulton.com/about",
            scene_file="arcade.webp",
            natural_w=1750,
            natural_h=700,
            stage_top=-12,
            show_author=False,
        ),
    ),
    (
        "projects",
        lambda: render_page_card(
            eyebrow="Projects",
            title="Empirical studies & data tools",
            subtitle="Quantitative analysis, data pipelines, and interactive work.",
            domain_text="israelfulton.com/projects",
            scene_file="studio.webp",
            natural_w=1857,
            natural_h=847,
            stage_top=-32,
            overlay_html=build_general_studio_easel_overlay(),
            show_author=True,
        ),
    ),
    (
        "writing",
        lambda: render_page_card(
            eyebrow="Writing",
            title="Limiting Factors",
            subtitle="Essays on economics, technology, institutions, and culture.",
            domain_text="israelfulton.com/writing",
            scene_file="square.webp",
            natural_w=1859,
            natural_h=846,
            stage_top=-18,
            overlay_html=build_broadsheet_newsstand_overlay(),
            show_author=True,
        ),
    ),
    (
        "contact",
        lambda: render_page_card(
            eyebrow="Contact",
            title="Get in touch",
            subtitle="Always happy to hear what you’re working on—coffee’s on me.",
            domain_text="israelfulton.com/contact",
            scene_file="concourse.webp",
            natural_w=1920,
            natural_h=819,
            stage_top=-28,
            overlay_html=build_contact_board_overlay(),
            show_author=True,
        ),
    ),
    (
        "seatdata",
        lambda: render_project_card(
            slug="seatdata",
            eyebrow="Empirical research",
            meta_right="Concert resale price dynamics · August 2026",
            title="How getting a deal on Ken Carson tickets led me to study nearly 1,000 concerts",
            title_size=41,
        ),
    ),
    (
        "first-amendment",
        lambda: render_project_card(
            slug="first-amendment",
            eyebrow="Law and economics",
            meta_right="Election model · Capital markets & speech",
            title="Truthful Representation:\nCampaign Finance and the First Amendment",
            title_size=42,
        ),
    ),
    (
        "matching-survey-responses",
        lambda: render_project_card(
            slug="matching-survey-responses",
            eyebrow="Pro bono project",
            meta_right="Google Sheets & Apps Script",
            title="Matching survey responses across school years",
            title_size=46,
        ),
    ),
]


def render_one(tmp_path: Path, name: str, builder) -> str:
    html_file = tmp_path / f"{name}.html"
    html_file.write_text(builder(), encoding="utf-8")
    out_png = OUT_DIR / f"{name}.png"
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--window-size=1200,630",
        f"--screenshot={out_png}",
        html_file.as_uri(),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return f"Generated {out_png.relative_to(ROOT)}"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    selected = set(sys.argv[1:])
    items = [(n, b) for n, b in CARDS if not selected or n in selected]
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for msg in pool.map(lambda pair: render_one(tmp_path, pair[0], pair[1]), items):
                print(msg)


if __name__ == "__main__":
    main()
