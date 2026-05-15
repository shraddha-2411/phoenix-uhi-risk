"""Render the ArcGIS Pro layers README as a typographically refined PDF.

Mirrors scripts/extra/build_blueprint_pdf.py: same engine (markdown -> WeasyPrint),
same Fraunces / Newsreader / Geist / JetBrains Mono palette, same warm-paper
A4 page geometry. The cover panel is tuned for the layer-pack context.

Run from repo root:
    .venv/bin/python scripts/extra/build_arcgis_readme_pdf.py
Output: output/arcgis_pro_layers/README.pdf
"""

from __future__ import annotations

import re
from pathlib import Path

import markdown
from weasyprint import CSS, HTML

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "output" / "arcgis_pro_layers" / "README.md"
OUT = ROOT / "output" / "arcgis_pro_layers" / "README.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)


def md_to_html(md_text: str) -> str:
    md = markdown.Markdown(
        extensions=[
            "extra",
            "sane_lists",
            "smarty",
            "toc",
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
            "toc": {"permalink": False, "toc_depth": "2-3"},
        },
    )
    return md.convert(md_text)


def split_title(html: str) -> tuple[str, str]:
    """Pull the first H1 out so it's not duplicated under the cover."""
    title_match = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.S)
    title = title_match.group(1).strip() if title_match else "ArcGIS Pro Layers"
    if title_match:
        html = html[: title_match.start()] + html[title_match.end() :]
        # Drop the immediate <hr/> that often follows the title.
        html = re.sub(r"^\s*<hr\s*/?>", "", html, count=1)
    return title, html


def remove_horizontal_rules(html: str) -> str:
    return re.sub(r"<hr\s*/?>", "", html)


def first_paragraph_dropcap(html: str) -> str:
    """Add a drop-cap to the first body paragraph."""
    match = re.search(r"<p>([A-Za-z])", html)
    if not match:
        return html
    start, end = match.span()
    letter = match.group(1)
    return (
        html[:start]
        + f'<p class="lead"><span class="dropcap">{letter}</span>'
        + html[end:]
    )


CSS_TEMPLATE = r"""
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght,SOFT,WONK@9..144,300..900,0..100,0..1&family=Newsreader:opsz,ital,wght@6..72,0,300..700;6..72,1,300..700&family=JetBrains+Mono:wght@400;500;700&family=Geist:wght@300;400;500;600&display=swap');

/* ── Page geometry ─────────────────────────────────────────────────── */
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
        content: "ArcGIS Pro Layer Pack · Phoenix Heat Risk";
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

/* ── Root tokens ───────────────────────────────────────────────────── */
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
}

* { box-sizing: border-box; }

html, body {
    background: var(--paper);
    color: var(--ink);
    font-family: "Newsreader", "Source Serif 4", Georgia, serif;
    font-optical-sizing: auto;
    font-size: 10.6pt;
    line-height: 1.55;
    text-rendering: geometricPrecision;
    hyphens: auto;
    -webkit-hyphens: auto;
    hanging-punctuation: first last;
}

body {
    text-align: justify;
}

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
        radial-gradient(ellipse 70% 50% at 8% 92%, rgba(107,68,35,0.08), transparent 60%),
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
    font-size: 64pt;
    line-height: 0.95;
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
    font-size: 18pt;
    line-height: 1.3;
    color: var(--ink-soft);
    max-width: 130mm;
    margin: 0 0 auto 0;
    text-align: left;
    hyphens: none;
}

.cover-meta {
    margin-top: auto;
    border-top: 0.5pt solid var(--rule);
    padding-top: 6mm;
    display: flex;
    flex-wrap: wrap;
    gap: 8mm 14mm;
    font-family: "Geist", sans-serif;
    font-size: 9pt;
    color: var(--ink-soft);
}

.cover-meta-item {
    display: flex;
    flex-direction: column;
    gap: 1.5mm;
}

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

.cover-meta-value code {
    font-family: "JetBrains Mono", monospace;
    font-size: 9pt;
    background: rgba(184,67,31,0.08);
    padding: 0.5mm 1.5mm;
    border-radius: 1mm;
    color: var(--ember);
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
    line-height: 1.35;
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

h3 {
    font-family: "Fraunces", serif;
    font-variation-settings: "opsz" 36;
    font-weight: 500;
    font-size: 12.5pt;
    letter-spacing: -0.005em;
    color: var(--umber);
    margin: 8mm 0 2.5mm 0;
    text-align: left;
    hyphens: none;
    page-break-after: avoid;
    break-after: avoid;
    line-height: 1.3;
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

/* ── Body text ─────────────────────────────────────────────────────── */
p {
    margin: 0 0 3.5mm 0;
    orphans: 2;
    widows: 2;
}

p.lead {
    font-size: 11.6pt;
    line-height: 1.5;
    color: var(--ink-soft);
    text-indent: 0;
    margin-top: 2mm;
}

p.lead .dropcap {
    font-family: "Fraunces", serif;
    font-variation-settings: "opsz" 144, "SOFT" 0, "WONK" 1;
    font-weight: 400;
    font-size: 56pt;
    line-height: 0.86;
    color: var(--ember);
    float: left;
    margin: 1mm 2.8mm -1mm 0;
    padding: 0;
}

li > p { margin-bottom: 1.5mm; }

strong {
    color: var(--ink);
    font-weight: 600;
}

em {
    color: var(--ink-soft);
    font-style: italic;
}

a {
    color: var(--ember);
    text-decoration: none;
    border-bottom: 0.4pt solid rgba(184,67,31,0.4);
}

/* ── Blockquote (used for the README's "tip" callout) ──────────────── */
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

/* ── Lists ─────────────────────────────────────────────────────────── */
ul, ol {
    margin: 2mm 0 4mm 0;
    padding-left: 6mm;
}

ul li, ol li {
    margin-bottom: 1.2mm;
    padding-left: 1mm;
}

ul li::marker {
    color: var(--ember);
    content: "▸  ";
    font-size: 9pt;
}

ol li::marker {
    font-family: "Fraunces", serif;
    font-style: italic;
    color: var(--ember);
    font-weight: 500;
}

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
    font-size: 7.2pt;
    line-height: 1.55;
    background: var(--paper-warm);
    border: 0.4pt solid var(--rule);
    border-left: 2pt solid var(--ember);
    color: var(--ink-soft);
    padding: 4mm 3mm 4mm 4mm;
    margin: 4mm -6mm 4mm -6mm;
    border-radius: 1mm;
    page-break-inside: avoid;
    white-space: pre-wrap;
    word-break: break-word;
    overflow-wrap: anywhere;
    text-align: left;
    hyphens: none;
}

pre code {
    background: transparent;
    border: 0;
    padding: 0;
    color: var(--ink-soft);
    font-size: inherit;
}

/* ── Tables ────────────────────────────────────────────────────────── */
table {
    width: 100%;
    border-collapse: collapse;
    margin: 4mm 0 6mm 0;
    font-size: 9.4pt;
    line-height: 1.35;
    page-break-inside: auto;
}

thead th {
    font-family: "Geist", sans-serif;
    font-weight: 600;
    font-size: 8pt;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    text-align: left;
    color: var(--ink);
    padding: 2.4mm 2.5mm;
    border-bottom: 1pt solid var(--ink);
    background: transparent;
    vertical-align: bottom;
}

tbody td {
    padding: 2.2mm 2.5mm;
    border-bottom: 0.3pt solid var(--rule);
    vertical-align: top;
    text-align: left;
    hyphens: auto;
    word-wrap: break-word;
    overflow-wrap: anywhere;
}

tbody tr:nth-child(even) td {
    background: rgba(217,205,182,0.18);
}

tbody tr:last-child td {
    border-bottom: 0.6pt solid var(--ink);
}

tbody td:first-child {
    font-family: "Geist", sans-serif;
    font-size: 8.6pt;
    color: var(--umber);
    font-weight: 500;
    letter-spacing: 0.02em;
    width: auto;
}

table tbody td code {
    font-size: 0.92em;
    word-break: break-all;
}

/* ── Horizontal rule ───────────────────────────────────────────────── */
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


COVER_HTML = """
<section class="cover">
  <div class="cover-eyebrow">Layer Pack · GEOG70812 Assessment 2</div>
  <div class="cover-rule"></div>
  <h1 class="cover-title">
    <span style="display:block;font-size:46pt;line-height:0.95;">
      Eight maps,<br/><em>one</em><br/>polygon —<br/>ready for ArcGIS&nbsp;Pro
    </span>
  </h1>
  <p class="cover-subtitle">
    Per-figure GeoPackage and Shapefile exports for the Phoenix nocturnal
    heat-risk assessment. Each layer carries only the columns relevant to
    that figure, with quintile classification and human-readable bin
    labels pre-baked so symbology in ArcGIS&nbsp;Pro reduces to a single
    <em>Unique&nbsp;Values</em> step.
  </p>
  <div class="cover-meta">
    <div class="cover-meta-item">
      <span class="cover-meta-label">Layers</span>
      <span class="cover-meta-value">8 maps · 387 tracts each</span>
    </div>
    <div class="cover-meta-item">
      <span class="cover-meta-label">Formats</span>
      <span class="cover-meta-value"><code>.gpkg</code> · <code>.shp</code></span>
    </div>
    <div class="cover-meta-item">
      <span class="cover-meta-label">Projection</span>
      <span class="cover-meta-value">EPSG:32612 · UTM&nbsp;12&nbsp;N</span>
    </div>
    <div class="cover-meta-item">
      <span class="cover-meta-label">Reproducible from</span>
      <span class="cover-meta-value"><code>scripts/10_export_arcgis_layers.py</code></span>
    </div>
  </div>
  <div class="cover-folio">— Drop a layer in ·<br/>symbolise &amp; go —</div>
</section>
"""


def build_html(md_text: str) -> str:
    body_html = md_to_html(md_text)
    _, body_html = split_title(body_html)
    body_html = remove_horizontal_rules(body_html)
    body_html = first_paragraph_dropcap(body_html)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>ArcGIS Pro Layer Pack — Phoenix Heat Risk</title>
</head>
<body>
{COVER_HTML}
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
