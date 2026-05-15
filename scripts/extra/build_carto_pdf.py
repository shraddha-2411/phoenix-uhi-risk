"""Render the A2 cartographic-standards markdown as a typographically refined PDF.

Run from repo root:
    .venv/bin/python scripts/extra/build_carto_pdf.py
Output: report/A2_cartographic_spec.pdf

Design language matches build_blueprint_pdf.py / build_report_pdf.py.
Two specific tweaks for this document:
  - H2 uses a numeric-leading style ("1. The colour logic ...").
  - Inline `colour-name` codes are styled like small swatches when adjacent
    to colour vocabulary (`#HEX` strings rendered with a small inline chip).
"""

from __future__ import annotations

import re
from pathlib import Path

import markdown
from weasyprint import HTML, CSS

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "report" / "A2_cartographic_spec.md"
OUT = ROOT / "report" / "A2_cartographic_spec.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)


def md_to_html(md_text: str) -> str:
    md = markdown.Markdown(
        extensions=[
            "extra",
            "sane_lists",
            "smarty",
            "tables",
            "fenced_code",
            "pymdownx.tilde",
            "pymdownx.caret",
            "pymdownx.betterem",
        ],
        extension_configs={
            "smarty": {
                "smart_dashes": True,
                "smart_quotes": True,
                "smart_ellipses": True,
            },
        },
    )
    return md.convert(md_text)


def split_front_matter(html: str) -> tuple[str, str, str]:
    """Pull the H1 + the metadata <p> block out as a cover/title block."""
    title_match = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.S)
    title = title_match.group(1).strip() if title_match else "Cartographic Spec"
    if title_match:
        html = html[: title_match.start()] + html[title_match.end() :]

    meta_match = re.search(r"<p>(<strong>Scope.*?)</p>", html, flags=re.S)
    meta_html = ""
    if meta_match:
        meta_html = meta_match.group(1)
        html = html[: meta_match.start()] + html[meta_match.end() :]
        html = re.sub(r"^\s*<hr\s*/?>", "", html, count=1)

    return title, meta_html, html


def decorate_h2_numbered(html: str) -> str:
    """H2 headings are like '1. The colour logic …'."""

    def repl(m: re.Match) -> str:
        attrs, inner = m.group(1), m.group(2)
        num_match = re.match(r"\s*(\d+)\.\s+(.*)", inner, flags=re.S)
        if not num_match:
            return m.group(0)
        num, rest = num_match.group(1), num_match.group(2)
        return (
            f'<h2{attrs}><span class="section-num">{num}</span>'
            f'<span class="section-title">{rest}</span></h2>'
        )

    return re.sub(r"<h2([^>]*)>(.*?)</h2>", repl, html, flags=re.S)


def decorate_h3_panels(html: str) -> str:
    """H3 headings are like 'F2(a) — MODIS night LST'. Style as panel cards."""

    def repl(m: re.Match) -> str:
        attrs, inner = m.group(1), m.group(2)
        # Match a leading code (F2, S3, F6(a), etc.) and a description.
        tag_match = re.match(r"\s*([A-Z]\d+(?:\([a-z]\))?)\s*[—\-—]\s*(.*)", inner, flags=re.S)
        if not tag_match:
            return f'<h3 class="standard-h3"{attrs}>{inner}</h3>'
        tag, rest = tag_match.group(1), tag_match.group(2)
        return (
            f'<h3 class="panel-h3"{attrs}>'
            f'<span class="panel-tag">{tag}</span>'
            f'<span class="panel-title">{rest}</span></h3>'
        )

    return re.sub(r"<h3([^>]*)>(.*?)</h3>", repl, html, flags=re.S)


def decorate_hex_swatches(html: str) -> str:
    """Render `#HHHHHH` codes inside <code> as inline swatches."""
    pattern = re.compile(r"<code>(#[0-9A-Fa-f]{6})</code>")
    return pattern.sub(
        lambda m: f'<span class="hex-chip" style="--hex:{m.group(1)}">'
                  f'<span class="hex-swatch"></span>'
                  f'<code>{m.group(1)}</code></span>',
        html,
    )


def remove_horizontal_rules(html: str) -> str:
    return re.sub(r"<hr\s*/?>", "", html)


CSS_TEMPLATE = r"""
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght,SOFT,WONK@9..144,300..900,0..100,0..1&family=Newsreader:opsz,ital,wght@6..72,0,300..700;6..72,1,300..700&family=JetBrains+Mono:wght@400;500;700&family=Geist:wght@300;400;500;600&display=swap');

@page {
    size: A4;
    margin: 22mm 24mm 24mm 24mm;
    background: #FAF6EE;

    @top-left {
        content: "GEOG70812 · Assessment 2";
        font-family: "Geist", "Inter", sans-serif;
        font-size: 8pt;
        font-weight: 400;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #8C7A66;
        margin-top: 10mm;
    }
    @top-right {
        content: "Cartographic Standards · Phoenix Heat Atlas";
        font-family: "Geist", "Inter", sans-serif;
        font-size: 8pt;
        font-weight: 400;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #8C7A66;
        margin-top: 10mm;
    }
    @bottom-center {
        content: counter(page);
        font-family: "Fraunces", serif;
        font-size: 10pt;
        font-style: italic;
        color: #6B4423;
        margin-bottom: 10mm;
    }
}

@page :first {
    margin: 0;
    background: #FAF6EE;
    @top-left { content: none; }
    @top-right { content: none; }
    @bottom-center { content: none; }
}

:root {
    --paper:        #FAF6EE;
    --paper-warm:   #F2EBDB;
    --ink:          #1A1410;
    --ink-soft:     #3A2F26;
    --muted:        #8C7A66;
    --rule:         #D9CDB6;
    --ember:        #B8431F;
    --umber:        #6B4423;
    --sage:         #5C6B4D;
    --hazard:       #B8431F;
    --exposure:     #3B6FB7;
    --vuln:         #7B4C9A;
    --mixed:        #A6A29A;
}

* { box-sizing: border-box; }

html, body {
    background: var(--paper);
    color: var(--ink);
    font-family: "Newsreader", "Source Serif 4", Georgia, serif;
    font-optical-sizing: auto;
    font-size: 10.4pt;
    line-height: 1.55;
    text-rendering: geometricPrecision;
    hyphens: auto;
    hanging-punctuation: first last;
}

body { text-align: left; }

/* ── Cover page ────────────────────────────────────────────────────── */
.cover {
    page: cover;
    height: 297mm;
    width: 210mm;
    padding: 28mm 28mm 24mm 28mm;
    page-break-after: always;
    position: relative;
    background:
        radial-gradient(ellipse 80% 60% at 90% 12%, rgba(184,67,31,0.10), transparent 60%),
        radial-gradient(ellipse 70% 50% at 8% 92%, rgba(123,76,154,0.08), transparent 60%),
        var(--paper);
    color: var(--ink);
    display: flex;
    flex-direction: column;
}

.cover-eyebrow {
    font-family: "Geist", sans-serif;
    font-size: 9pt;
    letter-spacing: 0.32em;
    text-transform: uppercase;
    color: var(--ember);
    font-weight: 500;
    margin-bottom: 4mm;
}

.cover-rule {
    width: 38mm;
    height: 1.2pt;
    background: var(--ember);
    margin-bottom: 18mm;
}

.cover-title {
    font-family: "Fraunces", serif;
    font-variation-settings: "opsz" 144, "SOFT" 30, "WONK" 1;
    font-weight: 400;
    font-size: 56pt;
    line-height: 0.96;
    letter-spacing: -0.025em;
    color: var(--ink);
    margin: 0 0 8mm 0;
    text-align: left;
    hyphens: none;
}

.cover-title em {
    font-style: italic;
    font-variation-settings: "opsz" 144, "SOFT" 50, "WONK" 1;
    color: var(--umber);
}

.cover-subtitle {
    font-family: "Newsreader", serif;
    font-style: italic;
    font-weight: 300;
    font-size: 16pt;
    line-height: 1.32;
    color: var(--ink-soft);
    max-width: 138mm;
    margin: 0 0 12mm 0;
    text-align: left;
    hyphens: none;
}

.cover-meta {
    margin-top: auto;
    border-top: 0.5pt solid var(--rule);
    padding-top: 6mm;
    display: flex;
    flex-wrap: wrap;
    gap: 6mm 14mm;
    font-family: "Geist", sans-serif;
    font-size: 9pt;
    color: var(--ink-soft);
}

.cover-meta-item { display: flex; flex-direction: column; gap: 1.5mm; }

.cover-meta-label {
    font-size: 7.2pt;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: var(--muted);
    font-weight: 500;
}

.cover-meta-value {
    font-family: "Fraunces", serif;
    font-size: 11pt;
    color: var(--ink);
    font-weight: 400;
}

.cover-folio {
    position: absolute;
    bottom: 18mm;
    right: 28mm;
    font-family: "Fraunces", serif;
    font-style: italic;
    font-size: 10pt;
    color: var(--muted);
    letter-spacing: 0.06em;
    text-align: right;
}

/* Cover ramps strip — inline in layout flow, between subtitle and meta */
.cover-ramps {
    display: grid;
    grid-template-columns: 1fr 1fr;
    column-gap: 10mm;
    row-gap: 4mm;
    margin: 0 0 auto 0;
    padding: 0;
}

.cover-ramp-row {
    display: flex;
    flex-direction: column;
    gap: 1.2mm;
}

.cover-ramp {
    height: 4.4mm;
    width: 100%;
    border-radius: 0.5mm;
    border: 0.3pt solid rgba(0,0,0,0.10);
}

.cover-ramp-label {
    font-family: "Geist", sans-serif;
    font-size: 7pt;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--muted);
}

/* ── Headings ──────────────────────────────────────────────────────── */
h1 {
    font-family: "Fraunces", serif;
    font-variation-settings: "opsz" 144, "SOFT" 20;
    font-weight: 500;
    font-size: 28pt;
    line-height: 1.05;
    letter-spacing: -0.018em;
    color: var(--ink);
    margin: 0 0 6mm 0;
}

h2 {
    font-family: "Fraunces", serif;
    font-variation-settings: "opsz" 72, "SOFT" 30;
    font-weight: 500;
    font-size: 19pt;
    line-height: 1.15;
    letter-spacing: -0.012em;
    color: var(--ink);
    margin: 14mm 0 4mm 0;
    padding-top: 4mm;
    border-top: 0.4pt solid var(--rule);
    text-align: left;
    hyphens: none;
    page-break-after: avoid;
    break-after: avoid;
}

h2 .section-num {
    display: inline-block;
    font-family: "Fraunces", serif;
    font-variation-settings: "opsz" 144, "SOFT" 70, "WONK" 1;
    font-style: italic;
    font-weight: 300;
    font-size: 28pt;
    color: var(--ember);
    line-height: 1;
    margin-right: 6mm;
    vertical-align: -1pt;
}

h2 .section-title { display: inline; }

/* H3 — figure-panel card heading ────────────────────────────── */
h3.panel-h3 {
    font-family: "Fraunces", serif;
    font-weight: 500;
    font-size: 12.5pt;
    margin: 8mm 0 2mm 0;
    color: var(--ink);
    text-align: left;
    hyphens: none;
    page-break-after: avoid;
    break-after: avoid;
    line-height: 1.3;
}

h3.panel-h3 .panel-tag {
    display: inline-block;
    font-family: "JetBrains Mono", "Menlo", monospace;
    font-size: 10pt;
    font-weight: 700;
    background: var(--paper-warm);
    color: var(--ember);
    padding: 0.7mm 2.4mm;
    border-radius: 1mm;
    border: 0.4pt solid rgba(184,67,31,0.32);
    letter-spacing: 0.02em;
    margin-right: 3mm;
    vertical-align: 1pt;
}

h3.panel-h3 .panel-title {
    display: inline;
}

h3.standard-h3 {
    font-family: "Fraunces", serif;
    font-weight: 500;
    font-size: 12.5pt;
    color: var(--umber);
    margin: 8mm 0 2.5mm 0;
}

h4, h5, h6 {
    font-family: "Geist", sans-serif;
    font-weight: 600;
    font-size: 10pt;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--ink);
    margin: 6mm 0 2mm 0;
    page-break-after: avoid;
    break-after: avoid;
}

p {
    margin: 0 0 3.5mm 0;
    orphans: 2;
    widows: 2;
}

li > p { margin-bottom: 1.5mm; }

strong { color: var(--ink); font-weight: 600; }
em     { color: var(--ink-soft); font-style: italic; }

a {
    color: var(--ember);
    text-decoration: none;
    border-bottom: 0.4pt solid rgba(184,67,31,0.4);
}

blockquote {
    margin: 5mm 0 5mm 4mm;
    padding: 1mm 0 1mm 6mm;
    border-left: 1pt solid var(--ember);
    font-family: "Newsreader", serif;
    font-style: italic;
    font-weight: 300;
    font-size: 11.5pt;
    line-height: 1.45;
    color: var(--ink-soft);
}

blockquote p { margin: 0; text-align: left; }

ul, ol { margin: 2mm 0 4mm 0; padding-left: 6mm; }
ul li, ol li { margin-bottom: 1.2mm; padding-left: 1mm; }
ul li::marker { color: var(--ember); content: "▸  "; font-size: 9pt; }
ol li::marker { font-family: "Fraunces", serif; font-style: italic; color: var(--ember); font-weight: 500; }

/* ── Inline + block code ───────────────────────────────────────────── */
code {
    font-family: "JetBrains Mono", "Menlo", monospace;
    font-size: 0.86em;
    background: rgba(107,68,35,0.07);
    color: var(--umber);
    padding: 0.4mm 1.4mm;
    border-radius: 0.8mm;
    border: 0.2pt solid rgba(107,68,35,0.15);
}

pre {
    font-family: "JetBrains Mono", "Menlo", monospace;
    font-size: 8.4pt;
    line-height: 1.55;
    background: var(--paper-warm);
    border: 0.4pt solid var(--rule);
    border-left: 2pt solid var(--ember);
    color: var(--ink-soft);
    padding: 4mm 3mm 4mm 4mm;
    margin: 4mm -2mm 4mm -2mm;
    border-radius: 1mm;
    page-break-inside: avoid;
    white-space: pre-wrap;
    word-break: break-word;
    overflow-wrap: anywhere;
    text-align: left;
    hyphens: none;
}

pre code { background: transparent; border: 0; padding: 0; color: var(--ink-soft); font-size: inherit; }

/* ── Hex-colour swatch chip ────────────────────────────────────────── */
.hex-chip {
    display: inline-flex;
    align-items: center;
    gap: 1.5mm;
    padding: 0;
    background: transparent;
    border: 0;
    margin: 0 0.4mm;
}

.hex-chip .hex-swatch {
    display: inline-block;
    width: 3.2mm;
    height: 3.2mm;
    border-radius: 0.6mm;
    background: var(--hex);
    border: 0.3pt solid rgba(0,0,0,0.18);
    flex-shrink: 0;
}

.hex-chip code {
    background: transparent;
    border: 0;
    padding: 0;
    font-size: 0.86em;
    color: var(--ink-soft);
}

/* ── Tables ────────────────────────────────────────────────────────── */
table {
    width: 100%;
    border-collapse: collapse;
    margin: 4mm 0 6mm 0;
    font-size: 8.8pt;
    line-height: 1.35;
    page-break-inside: auto;
}

thead th {
    font-family: "Geist", sans-serif;
    font-weight: 600;
    font-size: 7.6pt;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    text-align: left;
    color: var(--ink);
    padding: 2.4mm 2.4mm;
    border-bottom: 1pt solid var(--ink);
    background: transparent;
    vertical-align: bottom;
}

tbody td {
    padding: 2.0mm 2.4mm;
    border-bottom: 0.3pt solid var(--rule);
    vertical-align: top;
    text-align: left;
    hyphens: auto;
    word-wrap: break-word;
    overflow-wrap: anywhere;
}

tbody tr:nth-child(even) td { background: rgba(217,205,182,0.18); }
tbody tr:last-child td { border-bottom: 0.6pt solid var(--ink); }

tbody td:first-child {
    font-family: "Geist", sans-serif;
    font-size: 8pt;
    color: var(--umber);
    font-weight: 500;
    letter-spacing: 0.02em;
    width: auto;
}

table tbody td code { font-size: 0.92em; word-break: break-all; }

hr {
    border: none;
    margin: 8mm auto;
    width: 30mm;
    height: 0;
    border-top: 0.6pt solid var(--ember);
    text-align: center;
}

h1, h2, h3, h4 { page-break-after: avoid; }
pre, code { word-break: break-word; }
"""


def build_cover(meta_html: str) -> str:
    """Build a cover page HTML block with the four-ramp visual."""
    meta_pairs: list[tuple[str, str]] = []
    for m in re.finditer(
        r"<strong>([^:<]+):</strong>\s*(.*?)(?=(?:<strong>[^:<]+:</strong>)|$)",
        meta_html,
        flags=re.S,
    ):
        label = m.group(1).strip()
        value = m.group(2).strip().rstrip(".").strip()
        value = re.sub(r"\s*<br\s*/?>\s*$", "", value)
        if label and value:
            meta_pairs.append((label, value))

    meta_items = "\n".join(
        f"""<div class="cover-meta-item">
              <span class="cover-meta-label">{label}</span>
              <span class="cover-meta-value">{value}</span>
           </div>"""
        for label, value in meta_pairs
    )

    title_html = (
        '<span style="display:block;font-size:48pt;line-height:0.96;">'
        'A Ramp for<br/>Each <em>Dimension</em>,<br/>'
        'A Break for<br/>Each <em>Question</em></span>'
    )
    subtitle = (
        "Cartographic standards for the Phoenix nocturnal heat-risk atlas — "
        "colour ramps, class breaks, and sharing rules for every map "
        "(F1–F6) and every supplementary diagnostic (S1–S6)."
    )

    # Inline ramp swatches built from CSS gradients — laid out in flow between
    # subtitle and metadata strip so they cannot collide with either.
    ramps_html = """
      <div class="cover-ramps">
        <div class="cover-ramp-row">
          <div class="cover-ramp" style="background: linear-gradient(to right, #FCFFA4, #F98E09, #BC3754, #57106E, #000004);"></div>
          <div class="cover-ramp-label">Hazard · inferno_r</div>
        </div>
        <div class="cover-ramp-row">
          <div class="cover-ramp" style="background: linear-gradient(to right, #F7FBFF, #C6DBEF, #6BAED6, #2171B5, #08306B);"></div>
          <div class="cover-ramp-label">Exposure · Blues</div>
        </div>
        <div class="cover-ramp-row">
          <div class="cover-ramp" style="background: linear-gradient(to right, #FCFBFD, #DADAEB, #9E9AC8, #6A51A3, #3F007D);"></div>
          <div class="cover-ramp-label">Vulnerability · Purples</div>
        </div>
        <div class="cover-ramp-row">
          <div class="cover-ramp" style="background: linear-gradient(to right, #471164, #BB3654, #F98E09, #FCFFA4);"></div>
          <div class="cover-ramp-label">Risk · inferno_r_dark</div>
        </div>
      </div>
    """

    return f"""
    <section class="cover">
      <div class="cover-eyebrow">Phoenix Heat Atlas · Cartographic Spec</div>
      <div class="cover-rule"></div>
      <h1 class="cover-title">{title_html}</h1>
      <p class="cover-subtitle">{subtitle}</p>
      {ramps_html}
      <div class="cover-meta">
        {meta_items}
      </div>
      <div class="cover-folio">— Reference document ·<br/>generated 17 May 2026 —</div>
    </section>
    """


def build_html(md_text: str) -> str:
    body_html = md_to_html(md_text)
    title, meta_html, body_html = split_front_matter(body_html)
    body_html = remove_horizontal_rules(body_html)
    body_html = decorate_h2_numbered(body_html)
    body_html = decorate_h3_panels(body_html)
    body_html = decorate_hex_swatches(body_html)

    cover = build_cover(meta_html)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{title}</title>
</head>
<body>
{cover}
<main>
{body_html}
</main>
</body>
</html>
"""


def main() -> None:
    md_text = SRC.read_text(encoding="utf-8")
    html = build_html(md_text)
    HTML(string=html, base_url=str(ROOT)).write_pdf(
        OUT, stylesheets=[CSS(string=CSS_TEMPLATE)]
    )
    print(f"Wrote {OUT}  ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
