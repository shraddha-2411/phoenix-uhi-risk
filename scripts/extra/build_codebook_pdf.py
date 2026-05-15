"""Render the tracts_risk.csv codebook markdown as a typographically refined PDF.

Run from repo root:
    .venv/bin/python scripts/extra/build_codebook_pdf.py
Output: report/A2_codebook.pdf

Mirrors the design language of build_blueprint_pdf.py / build_report_pdf.py
but tuned for a reference-document layout:
  - Cover treats it as a companion artefact ("Column reference").
  - Each H3 column header gets a monospace tag instead of the numbered chip.
  - No drop-cap (technical reference, not narrative).
  - Tables are unchanged in style.
"""

from __future__ import annotations

import re
from pathlib import Path

import markdown
from weasyprint import HTML, CSS

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "report" / "A2_codebook.md"
OUT = ROOT / "report" / "A2_codebook.pdf"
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
    """Pull the first H1 + the metadata <p> block out as a cover/title block."""
    title_match = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.S)
    title = title_match.group(1).strip() if title_match else "Codebook"
    if title_match:
        html = html[: title_match.start()] + html[title_match.end() :]

    meta_match = re.search(r"<p>(<strong>Source.*?)</p>", html, flags=re.S)
    meta_html = ""
    if meta_match:
        meta_html = meta_match.group(1)
        html = html[: meta_match.start()] + html[meta_match.end() :]
        html = re.sub(r"^\s*<hr\s*/?>", "", html, count=1)

    return title, meta_html, html


def decorate_h2_alpha(html: str) -> str:
    """H2 headings are like 'A — TIGER/Line tract attributes'. Style the leading letter."""

    def repl(m: re.Match) -> str:
        attrs, inner = m.group(1), m.group(2)
        # match "A — Some text" or "A. Some text" where A is one capital letter.
        num_match = re.match(r"\s*([A-Z])\s*[—\-—]\s*(.*)", inner, flags=re.S)
        if not num_match:
            return m.group(0)
        letter, rest = num_match.group(1), num_match.group(2)
        return (
            f'<h2{attrs}><span class="section-num">{letter}</span>'
            f'<span class="section-title">{rest}</span></h2>'
        )

    return re.sub(r"<h2([^>]*)>(.*?)</h2>", repl, html, flags=re.S)


def decorate_h3_columns(html: str) -> str:
    """H3 headings are column names wrapped in <code>. Style as a column-tag chip."""

    def repl(m: re.Match) -> str:
        attrs, inner = m.group(1), m.group(2)
        # Match '<code>NAME</code>' optionally followed by trailing text or
        # multiple comma-separated codes.
        if "<code>" in inner:
            return f'<h3 class="column-h3"{attrs}>{inner}</h3>'
        return m.group(0)

    return re.sub(r"<h3([^>]*)>(.*?)</h3>", repl, html, flags=re.S)


def remove_horizontal_rules(html: str) -> str:
    return re.sub(r"<hr\s*/?>", "", html)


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
        content: "tracts_risk.csv · Column Codebook";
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
    font-size: 10.4pt;
    line-height: 1.55;
    text-rendering: geometricPrecision;
    hyphens: auto;
    -webkit-hyphens: auto;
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
    font-size: 30pt;
    color: var(--ember);
    line-height: 1;
    margin-right: 6mm;
    vertical-align: -1pt;
}

h2 .section-title { display: inline; }

/* H3 — column-name card heading ──────────────────────────── */
h3.column-h3 {
    font-family: "Fraunces", serif;
    font-weight: 500;
    font-size: 12pt;
    margin: 7mm 0 1.2mm 0;
    padding: 0 0 0 0;
    color: var(--ink);
    text-align: left;
    hyphens: none;
    page-break-after: avoid;
    break-after: avoid;
    line-height: 1.25;
}

h3.column-h3 code {
    font-family: "JetBrains Mono", "Menlo", monospace;
    font-size: 11pt;
    background: var(--paper-warm);
    color: var(--ember);
    padding: 0.7mm 2.4mm;
    border-radius: 1mm;
    border: 0.4pt solid rgba(184,67,31,0.32);
    font-weight: 600;
    letter-spacing: 0.01em;
    margin-right: 1mm;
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
    margin: 0 0 2.4mm 0;
    orphans: 2;
    widows: 2;
}

/* The first paragraph after each column h3 holds "Full name:" etc. We tighten
   those into a definition-list-like rhythm. */
h3.column-h3 + p,
h3.column-h3 + p + p,
h3.column-h3 + p + p + p,
h3.column-h3 + p + p + p + p,
h3.column-h3 + p + p + p + p + p {
    margin-bottom: 1.2mm;
}

p strong:first-child {
    font-family: "Geist", sans-serif;
    font-weight: 600;
    font-size: 0.86em;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--umber);
    margin-right: 1.5mm;
}

li > p { margin-bottom: 1.5mm; }

strong { color: var(--ink); font-weight: 600; }
em     { color: var(--ink-soft); font-style: italic; }

a {
    color: var(--ember);
    text-decoration: none;
    border-bottom: 0.4pt solid rgba(184,67,31,0.4);
}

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

/* keep the column block (h3 + its 5 short paras) together where possible */
h3.column-h3 { break-inside: avoid; }
"""


def build_cover(meta_html: str) -> str:
    """Build a cover-page HTML block from the metadata strip."""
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
        '<span style="display:block;font-size:50pt;line-height:0.96;">'
        'Column<br/>Codebook —<br/><em>tracts</em>_<em>risk</em>.csv</span>'
    )
    subtitle = (
        "A reference companion to the Phoenix nocturnal heat-risk dataset. "
        "Every column in the final 387-tract output table is documented by "
        "name, full meaning, what it represents, why it matters to the analysis, "
        "and field-level notes for downstream re-use."
    )

    return f"""
    <section class="cover">
      <div class="cover-eyebrow">Spatial Risk &amp; Responses · Column Reference</div>
      <div class="cover-rule"></div>
      <h1 class="cover-title">{title_html}</h1>
      <p class="cover-subtitle">{subtitle}</p>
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
    body_html = decorate_h2_alpha(body_html)
    body_html = decorate_h3_columns(body_html)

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
