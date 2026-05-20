#!/usr/bin/env python3
"""Render A2_draft.md into themed PDFs using ArcGIS figures.

Usage:
    python scripts/build_a2_pdf.py             # all three themes
    python scripts/build_a2_pdf.py editorial   # one theme

Three themes are defined: editorial, atlas, clean.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import markdown as md
from weasyprint import HTML, CSS

ROOT = Path(__file__).resolve().parent.parent
DRAFT = ROOT / "report" / "A2_draft.md"
ACK = ROOT / "report" / "data_acknowledgements.md"
BIB = ROOT / "report" / "references.bib"
FIG_DIR = ROOT / "output" / "ArcGIS Figures"
BUILD = ROOT / "report" / "build"
OUT_DIR = ROOT / "report"

THEMES = ("editorial", "atlas", "clean")


# ---------- BibTeX --------------------------------------------------------

_ENTRY_RE = re.compile(r"@(\w+)\s*\{\s*([^,]+),(.*?)\n\}\s*", re.DOTALL)
_FIELD_RE = re.compile(r"(\w+)\s*=\s*[\{\"](.+?)[\}\"]\s*[,]?", re.DOTALL)


def parse_bib(text: str) -> dict[str, dict]:
    entries: dict[str, dict] = {}
    # robust: find each entry using brace counting
    i = 0
    while i < len(text):
        m = re.search(r"@(\w+)\s*\{\s*([^,]+),", text[i:])
        if not m:
            break
        kind = m.group(1).lower()
        key = m.group(2).strip()
        start = i + m.end()
        depth = 1
        j = start
        while j < len(text) and depth > 0:
            c = text[j]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            j += 1
        body = text[start : j - 1]
        fields: dict[str, str] = {"_type": kind}
        # parse fields
        k = 0
        while k < len(body):
            fm = re.match(r"\s*(\w+)\s*=\s*", body[k:])
            if not fm:
                k += 1
                continue
            name = fm.group(1).lower()
            k += fm.end()
            # value: braced or quoted
            if k >= len(body):
                break
            if body[k] == "{":
                d = 1
                k += 1
                vstart = k
                while k < len(body) and d > 0:
                    if body[k] == "{":
                        d += 1
                    elif body[k] == "}":
                        d -= 1
                    k += 1
                value = body[vstart : k - 1]
            elif body[k] == '"':
                k += 1
                vstart = k
                while k < len(body) and body[k] != '"':
                    k += 1
                value = body[vstart:k]
                k += 1
            else:
                vstart = k
                while k < len(body) and body[k] not in ",\n":
                    k += 1
                value = body[vstart:k].strip()
            # strip trailing comma & whitespace
            while k < len(body) and body[k] in ", \n\t":
                k += 1
            fields[name] = re.sub(r"\s+", " ", value).strip()
        entries[key] = fields
        i = j
    return entries


def _strip_braces(s: str) -> str:
    return s.replace("{", "").replace("}", "")


def _format_authors(raw: str) -> str:
    raw = _strip_braces(raw)
    parts = [p.strip() for p in re.split(r"\s+and\s+", raw) if p.strip()]
    out = []
    for p in parts:
        if p.lower() == "others":
            out.append("et al.")
            continue
        if "," in p:
            surname, given = [x.strip() for x in p.split(",", 1)]
            initials = " ".join(
                [x[0] + "." for x in re.split(r"[\s\-]+", given) if x]
            )
            out.append(f"{surname}, {initials}")
        else:
            tokens = p.split()
            surname = tokens[-1]
            initials = " ".join([t[0] + "." for t in tokens[:-1]])
            out.append(f"{surname}, {initials}".strip(", "))
    if not out:
        return ""
    if len(out) == 1:
        return out[0]
    return ", ".join(out[:-1]) + " & " + out[-1]


def format_reference(entry: dict) -> str:
    authors = _format_authors(entry.get("author", ""))
    year = _strip_braces(entry.get("year", "n.d."))
    title = _strip_braces(entry.get("title", ""))
    kind = entry.get("_type", "article")

    if kind == "article":
        journal = _strip_braces(entry.get("journal", ""))
        vol = entry.get("volume", "")
        num = entry.get("number", "")
        pages = entry.get("pages", "").replace("--", "–")
        loc = vol + (f"({num})" if num else "")
        tail = f"<em>{journal}</em>"
        if loc:
            tail += f", {loc}"
        if pages:
            tail += f", {pages}"
        return f"{authors} ({year}) '{title}'. {tail}."
    if kind in ("techreport", "report"):
        inst = _strip_braces(entry.get("institution", ""))
        addr = _strip_braces(entry.get("address", ""))
        tail = inst + (f", {addr}" if addr else "")
        return f"{authors} ({year}) <em>{title}</em>. {tail}."
    if kind == "misc":
        how = _strip_braces(entry.get("howpublished", ""))
        url = entry.get("url", "")
        tail = how
        if url:
            tail += f". {url}"
        return f"{authors} ({year}) <em>{title}</em>. {tail}."
    if kind in ("book",):
        pub = _strip_braces(entry.get("publisher", ""))
        return f"{authors} ({year}) <em>{title}</em>. {pub}."
    return f"{authors} ({year}) {title}."


def sort_key(entry: dict) -> tuple:
    a = _format_authors(entry.get("author", "")).lower()
    y = entry.get("year", "9999")
    return (a, y)


# ---------- Markdown body -------------------------------------------------

def md_to_html(text: str) -> str:
    return md.markdown(
        text,
        extensions=["tables", "extra", "smarty"],
        output_format="html5",
    )


# ---------- Figure plates -------------------------------------------------

# Maps figure label → list of (path, sub-caption) tuples for panels, and main caption
FIGURES = {
    "F1": {
        "panels": [(FIG_DIR / "AOI.png", None)],
        "title": "Study area",
        "caption": (
            "Figure&nbsp;1.&nbsp; Study area. The 387 census tracts of the City "
            "of Phoenix, Arizona analysed in this assessment, shown in national "
            "and state context. TIGER/Line 2025 tracts intersected with the "
            "TIGER/Line 2024 Phoenix place polygon."
        ),
    },
    "F2": {
        "panels": [
            (FIG_DIR / "LST.png", "(a) Mean nocturnal LST (°C), May–Sep 2023"),
            (FIG_DIR / "DNB.png", "(b) DNB radiance (nW cm⁻² sr⁻¹) — context only"),
        ],
        "title": "Hazard inputs",
        "caption": (
            "Figure&nbsp;2.&nbsp; Hazard inputs. (a) Tract-mean MODIS Aqua MYD11A2 "
            "night LST averaged over 1 May – 30 September 2023, used directly as "
            "<em>H_idx</em>. (b) VIIRS Black Marble VNP46A2 DNB radiance retained "
            "as a contextual panel; excluded from the composite hazard on "
            "principled grounds (§2.2)."
        ),
    },
    "F3": {
        "panels": [
            (FIG_DIR / "PWD.png", "(a) Population-weighted density (residents km⁻²)"),
            (FIG_DIR / "Vulnerability.png", "(b) Composite vulnerability index"),
        ],
        "title": "Exposure & Vulnerability",
        "caption": (
            "Figure&nbsp;3.&nbsp; Exposure and vulnerability inputs. (a) WorldPop USA "
            "2020-derived population-weighted density (PWD); log-transformed before "
            "min-max normalisation. (b) Equal-weight mean of four ACS 2018–2022 "
            "indicators (V1 elderly, V2 poverty, V3 pre-1980 housing, V4 outdoor "
            "workers)."
        ),
    },
    "F4": {
        "panels": [(FIG_DIR / "Risk.png", None)],
        "title": "Composite risk",
        "caption": (
            "Figure&nbsp;4.&nbsp; Composite risk surface. <em>Risk = H × E × V</em>, "
            "min-max-rescaled and classified into quintiles. The highest-risk tracts "
            "concentrate in central and south Phoenix; affluent northern and "
            "eastern fringes occupy the lowest quintile."
        ),
    },
    "F5": {
        "panels": [
            (FIG_DIR / "DD.png", "(a) Spatial classification"),
            (FIG_DIR / "DD graph.jpeg", "(b) Component values along the risk gradient"),
        ],
        "title": "Dominant-driver classification",
        "caption": (
            "Figure&nbsp;5.&nbsp; Dominant-driver classification. (a) Each tract "
            "tagged H-, E-, or V-led where any z-scored component exceeds +0.5σ "
            "above the city mean, otherwise <em>mixed</em>. (b) <em>V_idx</em> rises "
            "sharply through the top quintile (Q5), confirming that vulnerability "
            "discriminates among the highest-risk tracts more than hazard or exposure."
        ),
    },
    "F6": {
        "panels": [
            (FIG_DIR / "recommendations seperate" / "Cool-roof.png",
             "(a) Cool-roof retrofit suitability"),
            (FIG_DIR / "recommendations seperate" / "Tree-canopy.png",
             "(b) Tree-canopy expansion suitability"),
        ],
        "title": "Intervention surfaces",
        "caption": (
            "Figure&nbsp;6.&nbsp; Driver-prescriptive intervention surfaces. "
            "Cool-roof retrofit (a) and tree-canopy expansion (b) priority surfaces; "
            "28 tracts fall in the top decile of both surfaces and the top quintile "
            "of risk — combined-intervention targets for the Phoenix Office of Heat "
            "Response & Mitigation."
        ),
    },
    "F7": {
        "panels": [(FIG_DIR / "Hotspot.png", None)],
        "title": "Hotspot diagnostic",
        "caption": (
            "Figure&nbsp;7.&nbsp; Getis-Ord <em>Gi*</em> hotspot diagnostic of the "
            "composite risk surface. The contiguous 99 %-confidence hot cluster "
            "in central-south Phoenix corroborates the spatial pattern reported by "
            "Harlan et&nbsp;al. (2013) and Hondula et&nbsp;al. (2014)."
        ),
    },
}


def figure_block(label: str, theme: str) -> str:
    fig = FIGURES[label]
    panels = fig["panels"]
    body = []
    panel_class = "panels-1" if len(panels) == 1 else f"panels-{len(panels)}"
    body.append(f'<figure class="plate {panel_class}" id="fig-{label}">')
    body.append('<div class="plate-images">')
    for path, sub in panels:
        rel = path.as_uri()
        body.append('<div class="panel">')
        body.append(f'<img src="{rel}" alt="" />')
        if sub:
            body.append(f'<figcaption class="sub">{sub}</figcaption>')
        body.append('</div>')
    body.append('</div>')
    body.append(f'<figcaption class="main">{fig["caption"]}</figcaption>')
    body.append('</figure>')
    return "\n".join(body)


# ---------- Document assembly --------------------------------------------

# Map markdown section anchors → figures inserted directly after that heading
SECTION_FIGURES = {
    "## 2. Methodology": ["F1"],
    "## 3. Results": ["F2", "F3", "F4", "F5", "F7"],
    "## 5. Recommendations": ["F6"],
}


def split_body(md_text: str) -> tuple[str, str, str]:
    """Return (front_meta_html, body_html_with_figures, ack_html)."""
    # Drop the in-file front matter (title, course code etc.) — we put it on the cover.
    lines = md_text.splitlines()
    # Find the first '## 1.' (Introduction) heading
    idx = next(i for i, ln in enumerate(lines) if ln.startswith("## 1."))
    body_md = "\n".join(lines[idx:])

    # Strip trailing acknowledgements stub lines we'll replace
    body_md = re.sub(
        r"\n\*Data acknowledgements:.*?$",
        "",
        body_md,
        flags=re.DOTALL,
    )
    body_md = re.sub(r"\n---\s*$", "", body_md.strip(), flags=re.MULTILINE).strip()

    # Insert figures right after each target heading
    for heading, figs in SECTION_FIGURES.items():
        block = "\n\n" + "\n\n".join(figure_block(f, "") for f in figs) + "\n\n"
        body_md = body_md.replace(heading, heading + block)

    body_html = md_to_html(body_md)

    ack_html = md_to_html(ACK.read_text())
    # Drop the H1 from acknowledgements; we'll wrap in our own section
    ack_html = re.sub(r"<h1>.*?</h1>", "", ack_html, count=1)
    return "", body_html, ack_html


def build_references_html(bib: dict[str, dict]) -> str:
    items = sorted(bib.values(), key=sort_key)
    out = ['<ol class="references">']
    for e in items:
        out.append(f"<li>{format_reference(e)}</li>")
    out.append("</ol>")
    return "\n".join(out)


# ---------- Themes --------------------------------------------------------

COMMON_CSS = r"""
@page {
    size: A4;
    margin: 22mm 20mm 24mm 20mm;
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: var(--font-body); color: var(--ink); line-height: 1.55;
       font-size: 10.5pt; background: var(--paper); }

h1, h2, h3, h4 { font-family: var(--font-display); color: var(--ink-strong);
                 line-height: 1.15; margin: 1.4em 0 0.5em; font-weight: 600; }
h1 { font-size: 22pt; }
h2 { font-size: 15.5pt; }
h3 { font-size: 12.5pt; }
h4 { font-size: 11pt; }

p { margin: 0 0 0.55em; text-align: justify; hyphens: auto; }
em { font-style: italic; }
strong { font-weight: 700; }

table { width: 100%; border-collapse: collapse; margin: 0.6em 0 1.2em;
        font-size: 9.5pt; page-break-inside: avoid; }
th, td { padding: 6pt 8pt; vertical-align: top; text-align: left; }
thead th { border-bottom: 1.2pt solid var(--ink-strong);
           border-top: 1.2pt solid var(--ink-strong);
           font-family: var(--font-display); font-weight: 600;
           text-transform: var(--th-tt, none); letter-spacing: 0.02em; }
tbody tr { border-bottom: 0.4pt solid var(--rule); }
tbody tr:last-child { border-bottom: 1.2pt solid var(--ink-strong); }

ol.references { padding-left: 1.2em; counter-reset: ref; font-size: 9.5pt; }
ol.references li { padding-left: 4pt; margin-bottom: 0.4em; line-height: 1.4;
                   text-align: left; }

figure.plate { margin: 1em 0 1.4em; page-break-inside: avoid;
               break-inside: avoid; }
figure.plate .plate-images { display: flex; gap: 8pt; align-items: flex-start; }
figure.plate.panels-1 .plate-images { display: block; }
figure.plate .panel { flex: 1 1 0; min-width: 0; }
figure.plate.panels-1 .panel img { max-height: 165mm; width: auto;
                                   margin: 0 auto; display: block; }
figure.plate img { width: 100%; height: auto; display: block; }
figure.plate .sub { font-size: 8.5pt; margin-top: 4pt;
                    font-family: var(--font-display); color: var(--ink-strong); }
figure.plate .main { font-size: 9pt; line-height: 1.45; margin-top: 8pt;
                     color: var(--ink-soft); }
table { page-break-inside: avoid; break-inside: avoid; }
ol.references li { page-break-inside: avoid; break-inside: avoid; }

.cover, .toc-page, .ref-page, .ack-page { page-break-after: always; }
.cover { page-break-before: always; }

/* avoid widows */
h2, h3, h4 { page-break-after: avoid; }
"""


THEME_CSS = {
    # ============================================================
    "editorial": r"""
:root {
    --paper: #f6f1e7;
    --ink: #1f1a17;
    --ink-strong: #0d0907;
    --ink-soft: #4a3f37;
    --rule: #cbb89a;
    --accent: #b04a2c;          /* desert terracotta */
    --accent-soft: #e7c8b3;
    --shadow: rgba(31,26,23,0.10);
    --font-body: "Iowan Old Style", "Charter", "Hoefler Text", "Iowan", serif;
    --font-display: "Big Caslon", "Didot", "Hoefler Text", "Iowan Old Style", serif;
    --font-mono: "Menlo", "Courier New", monospace;
}

@page {
    @top-left {
        content: "Spatial Risk Assessment — Phoenix";
        font-family: var(--font-display);
        font-style: italic;
        font-size: 8.5pt;
        color: #6e5b4a;
        margin-top: 12mm;
    }
    @top-right {
        content: "GEOG70812 · 14339293";
        font-family: var(--font-display);
        font-size: 8.5pt;
        letter-spacing: 0.08em;
        color: #6e5b4a;
        margin-top: 12mm;
    }
    @bottom-center {
        content: counter(page);
        font-family: var(--font-display);
        font-size: 9pt;
        color: var(--ink-strong);
        margin-bottom: 12mm;
    }
}
@page:first {
    @top-left { content: none; }
    @top-right { content: none; }
    @bottom-center { content: none; }
    margin: 0;
}

body { background: var(--paper); }

.cover {
    height: 297mm; width: 210mm;
    padding: 32mm 28mm 30mm;
    position: relative;
    background:
      radial-gradient(120% 60% at 80% 0%, rgba(176,74,44,0.22), transparent 55%),
      radial-gradient(80% 50% at 0% 100%, rgba(122,74,120,0.14), transparent 60%),
      var(--paper);
}
.cover::before {
    content: "";
    position: absolute;
    top: 22mm; right: 28mm; left: 28mm;
    border-top: 0.6pt solid var(--ink-strong);
}
.cover::after {
    content: "";
    position: absolute;
    bottom: 22mm; right: 28mm; left: 28mm;
    border-top: 0.6pt solid var(--ink-strong);
}
.cover .eyebrow {
    font-family: var(--font-display);
    font-size: 9.5pt;
    letter-spacing: 0.32em;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 14mm;
    margin-top: 4mm;
}
.cover h1 {
    font-family: var(--font-display);
    font-size: 44pt;
    line-height: 1.02;
    margin: 0 0 14mm;
    color: var(--ink-strong);
    letter-spacing: -0.01em;
}
.cover h1 em {
    font-style: italic;
    color: var(--accent);
    font-weight: 400;
}
.cover .deck {
    font-family: var(--font-body);
    font-size: 13pt;
    font-style: italic;
    line-height: 1.45;
    max-width: 145mm;
    color: var(--ink);
    margin-bottom: 20mm;
}
.cover .meta {
    position: absolute;
    bottom: 30mm; left: 28mm; right: 28mm;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    font-family: var(--font-display);
    font-size: 9.5pt;
    letter-spacing: 0.08em;
}
.cover .meta div { line-height: 1.6; }
.cover .meta .label {
    text-transform: uppercase;
    color: var(--accent);
    font-size: 8pt;
    letter-spacing: 0.24em;
    display: block;
}
.cover .meta .value {
    color: var(--ink-strong);
    font-size: 11pt;
    letter-spacing: 0.02em;
}
.cover .colophon {
    position: absolute;
    bottom: 14mm; right: 28mm;
    font-family: var(--font-display);
    font-style: italic;
    font-size: 8.5pt;
    color: var(--ink-soft);
}
.cover .ornament {
    position: absolute;
    top: 30mm; right: 28mm;
    width: 28mm; height: 28mm;
    border: 0.4pt solid var(--ink-strong);
    transform: rotate(45deg);
}
.cover .ornament-inner {
    position: absolute;
    top: 36mm; right: 34mm;
    width: 16mm; height: 16mm;
    border: 0.4pt solid var(--accent);
    transform: rotate(45deg);
}
.cover .city-tag {
    position: absolute;
    top: 96mm; right: 28mm;
    font-family: var(--font-display);
    font-size: 8.5pt;
    letter-spacing: 0.32em;
    text-transform: uppercase;
    color: var(--ink-soft);
    writing-mode: vertical-rl;
    transform: rotate(180deg);
}

/* TOC */
.toc-page { padding-top: 8mm; }
.toc-page h2 {
    font-family: var(--font-display);
    font-size: 24pt;
    margin: 0 0 12mm;
    color: var(--ink-strong);
}
.toc-page h2::after {
    content: "";
    display: block;
    width: 30mm; height: 0.6pt;
    background: var(--accent);
    margin-top: 6mm;
}
.toc-list { list-style: none; padding: 0; margin: 0; }
.toc-list li {
    display: flex; align-items: baseline;
    padding: 5pt 0;
    border-bottom: 0.3pt dotted var(--rule);
    font-family: var(--font-display);
    font-size: 11pt;
}
.toc-list .num {
    font-family: var(--font-display);
    color: var(--accent);
    width: 14mm;
    letter-spacing: 0.06em;
}
.toc-list .title { flex: 1; color: var(--ink-strong); }
.toc-list .pg {
    font-family: var(--font-display);
    color: var(--ink-soft);
    font-variant-numeric: tabular-nums;
}

/* body refinements */
h2 {
    font-family: var(--font-display);
    color: var(--ink-strong);
    margin-top: 1.4em;
    padding-top: 0.4em;
    border-top: 0.5pt solid var(--rule);
    font-weight: 400;
}
h2 .secnum {
    color: var(--accent);
    font-family: var(--font-display);
    font-style: italic;
    font-weight: 400;
    margin-right: 0.4em;
    font-size: 0.78em;
    letter-spacing: 0.06em;
}
h3 {
    font-family: var(--font-display);
    font-size: 12pt;
    color: var(--accent);
    text-transform: uppercase;
    letter-spacing: 0.14em;
    font-weight: 600;
}

/* enlarged initial letter on the introduction's first paragraph */
section.intro p:first-of-type::first-letter {
    font-family: var(--font-display);
    font-size: 2.4em;
    line-height: 1;
    color: var(--accent);
    font-weight: 400;
    letter-spacing: -0.02em;
}

table th { background: transparent; color: var(--ink-strong); }
table tbody tr:nth-child(odd) { background: rgba(176,74,44,0.04); }

figure.plate .main {
    border-top: 0.4pt solid var(--rule);
    padding-top: 6pt;
    font-family: var(--font-body);
    font-style: italic;
}
figure.plate .sub {
    font-style: italic;
    color: var(--accent);
}

.ref-page h2 { border-top: none; }
.ack-page h2 { border-top: none; }
""",

    # ============================================================
    "atlas": r"""
:root {
    --paper: #ece6d8;
    --ink: #1d1c1a;
    --ink-strong: #0a0807;
    --ink-soft: #514a40;
    --rule: #8a7a64;
    --accent: #a64926;        /* USGS rust */
    --accent-cool: #284a6a;   /* atlas navy */
    --highlight: #d4a82c;     /* topographic gold */
    --font-body: "Athelas", "Iowan Old Style", "Charter", serif;
    --font-display: "DIN Condensed Bold", "Futura", "Avenir Next Condensed", "Helvetica Neue", sans-serif;
    --font-mono: "Menlo", "Courier New", monospace;
    --th-tt: uppercase;
}

@page {
    background:
      repeating-linear-gradient(0deg, rgba(168,73,38,0) 0, rgba(168,73,38,0) 12mm, rgba(168,73,38,0.02) 12mm, rgba(168,73,38,0.02) 12.2mm);
    @top-center {
        content: "PHOENIX  ·  NOCTURNAL HEAT RISK  ·  ASSESSMENT 2";
        font-family: var(--font-display);
        font-size: 8pt;
        letter-spacing: 0.32em;
        color: var(--ink-strong);
        margin-top: 12mm;
    }
    @bottom-left {
        content: "GEOG70812 / 14339293";
        font-family: var(--font-mono);
        font-size: 7.5pt;
        color: var(--ink-soft);
        margin-bottom: 12mm;
    }
    @bottom-right {
        content: "PLATE " counter(page);
        font-family: var(--font-display);
        font-size: 8.5pt;
        letter-spacing: 0.18em;
        color: var(--accent);
        margin-bottom: 12mm;
    }
}
@page:first {
    background: none;
    @top-center { content: none; }
    @bottom-left { content: none; }
    @bottom-right { content: none; }
    margin: 0;
}

body { background: var(--paper); }

/* COVER — atlas plate */
.cover {
    height: 297mm; width: 210mm;
    padding: 0;
    position: relative;
    background:
      linear-gradient(180deg, #1d1c1a 0%, #1d1c1a 56%, var(--paper) 56%, var(--paper) 100%);
    color: #f1ead7;
}
.cover::before {
    content: "";
    position: absolute;
    top: 56%;
    left: 0; right: 0;
    height: 6mm;
    background:
      repeating-linear-gradient(90deg, var(--accent) 0 6mm, transparent 6mm 12mm);
}
.cover .grid-corner {
    position: absolute;
    width: 14mm; height: 14mm;
    border: 0.5pt solid var(--accent);
}
.cover .gc-tl { top: 14mm; left: 14mm; }
.cover .gc-tr { top: 14mm; right: 14mm; }
.cover .gc-bl { bottom: 14mm; left: 14mm; border-color: var(--ink-strong); }
.cover .gc-br { bottom: 14mm; right: 14mm; border-color: var(--ink-strong); }

.cover .lat-grid {
    position: absolute;
    top: 22mm;
    left: 22mm;
    right: 22mm;
    height: 130mm;
    background:
      linear-gradient(rgba(241,234,215,0.10) 1px, transparent 1px) 0 0/100% 14mm,
      linear-gradient(90deg, rgba(241,234,215,0.10) 1px, transparent 1px) 0 0/14mm 100%;
}

.cover .eyebrow {
    position: absolute;
    top: 30mm; left: 28mm;
    font-family: var(--font-display);
    font-size: 8.5pt;
    letter-spacing: 0.42em;
    color: var(--highlight);
}
.cover .coords {
    position: absolute;
    top: 30mm; right: 28mm;
    font-family: var(--font-mono);
    font-size: 8pt;
    color: #c9bfa6;
    text-align: right;
    line-height: 1.5;
}
.cover h1 {
    position: absolute;
    top: 64mm; left: 28mm; right: 60mm;
    font-family: var(--font-display);
    font-size: 38pt;
    line-height: 1.0;
    margin: 0;
    color: #f6efd9;
    letter-spacing: 0.01em;
    text-transform: uppercase;
}
.cover h1 em {
    color: var(--highlight);
    font-style: normal;
}
.cover .deck {
    position: absolute;
    top: 138mm; left: 28mm; right: 60mm;
    font-family: var(--font-body);
    font-style: italic;
    font-size: 11.5pt;
    line-height: 1.45;
    color: #d8cfb6;
}
.cover .scalebar {
    position: absolute;
    bottom: 100mm; left: 28mm;
    width: 50mm; height: 2.4mm;
    background:
      linear-gradient(90deg,
        var(--accent) 0 25%,
        var(--paper) 25% 50%,
        var(--accent) 50% 75%,
        var(--paper) 75% 100%);
    border: 0.5pt solid var(--ink-strong);
}
.cover .scalebar-label {
    position: absolute;
    bottom: 94mm; left: 28mm;
    font-family: var(--font-mono);
    font-size: 7.5pt;
    letter-spacing: 0.1em;
    color: var(--ink-strong);
}
.cover .meta {
    position: absolute;
    bottom: 28mm; left: 28mm; right: 28mm;
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8mm;
}
.cover .meta .field { line-height: 1.5; }
.cover .meta .label {
    font-family: var(--font-display);
    font-size: 7.5pt;
    letter-spacing: 0.18em;
    color: var(--accent);
    text-transform: uppercase;
    margin-bottom: 2mm;
}
.cover .meta .value {
    font-family: var(--font-mono);
    font-size: 9pt;
    color: var(--ink-strong);
}

/* TOC */
.toc-page h2 {
    font-family: var(--font-display);
    font-size: 26pt;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 0 0 8mm;
    color: var(--ink-strong);
    border-bottom: 1.5pt solid var(--accent);
    padding-bottom: 4mm;
}
.toc-list { list-style: none; padding: 0; margin: 0; }
.toc-list li {
    display: flex; align-items: baseline;
    padding: 5pt 0;
    border-bottom: 0.3pt solid var(--rule);
    font-family: var(--font-body);
    font-size: 11pt;
}
.toc-list .num {
    font-family: var(--font-display);
    color: var(--accent);
    width: 18mm;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}
.toc-list .title { flex: 1; color: var(--ink-strong); }
.toc-list .pg {
    font-family: var(--font-mono);
    color: var(--ink-soft);
}

/* body */
h2 {
    font-family: var(--font-display);
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-size: 17pt;
    color: var(--ink-strong);
    border-bottom: 1pt solid var(--accent);
    padding-bottom: 4pt;
    margin-top: 1.6em;
    font-weight: 400;
}
h2 .secnum {
    font-family: var(--font-display);
    color: var(--accent);
    margin-right: 0.6em;
}
h3 {
    font-family: var(--font-display);
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--accent);
    font-size: 11pt;
    border-left: 2pt solid var(--accent);
    padding-left: 6pt;
    font-weight: 400;
}

table thead th {
    background: var(--ink-strong);
    color: var(--paper);
    border: none;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-family: var(--font-display);
}
table tbody tr { border-bottom: 0.4pt solid var(--rule); }
table tbody tr:nth-child(odd) { background: rgba(168,73,38,0.05); }
table tbody tr:last-child { border-bottom: 1pt solid var(--ink-strong); }

figure.plate {
    background: #fbf7ec;
    border: 0.4pt solid var(--ink-strong);
    padding: 6pt 8pt;
    box-shadow: 2pt 2pt 0 var(--accent);
    margin: 1em 0 1.6em;
}
figure.plate .plate-images { gap: 6pt; }
figure.plate .panel { background: white; padding: 4pt; border: 0.3pt solid var(--rule); }
figure.plate .sub {
    font-family: var(--font-display);
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--accent);
    font-size: 8pt;
    margin-top: 4pt;
}
figure.plate .main {
    font-family: var(--font-body);
    font-size: 8.5pt;
    line-height: 1.45;
    color: var(--ink-soft);
    border-top: 0.3pt solid var(--rule);
    padding-top: 5pt;
    margin-top: 8pt;
}
figure.plate .main::first-line {
    font-family: var(--font-display);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--ink-strong);
    font-size: 9pt;
}

ol.references {
    columns: 1;
    font-family: var(--font-body);
}
""",

    # ============================================================
    "clean": r"""
:root {
    --paper: #ffffff;
    --ink: #14181f;
    --ink-strong: #05080d;
    --ink-soft: #555c66;
    --rule: #c8ccd1;
    --accent: #1f3b6b;        /* deep prussian — restrained academic blue */
    --accent-soft: #d6dde9;
    --font-body: "Charter", "Iowan Old Style", "Hoefler Text", "Times New Roman", serif;
    --font-display: "Charter", "Hoefler Text", "Times New Roman", serif;
    --font-mono: "Menlo", "Courier New", monospace;
}

@page {
    @top-right {
        content: "GEOG70812 · 14339293";
        font-family: var(--font-display);
        font-size: 8.5pt;
        color: var(--ink-soft);
        margin-top: 12mm;
    }
    @top-left {
        content: "Phoenix nocturnal heat risk";
        font-family: var(--font-display);
        font-style: italic;
        font-size: 8.5pt;
        color: var(--ink-soft);
        margin-top: 12mm;
    }
    @bottom-center {
        content: counter(page);
        font-family: var(--font-display);
        font-size: 9pt;
        color: var(--ink-strong);
        margin-bottom: 12mm;
    }
}
@page:first {
    @top-right { content: none; }
    @top-left { content: none; }
    @bottom-center { content: none; }
}

body { background: var(--paper); font-size: 10.5pt; }

.cover {
    padding: 30mm 22mm 30mm;
    height: 297mm;
    position: relative;
}
.cover::before {
    content: "";
    position: absolute;
    top: 30mm; left: 22mm; right: 22mm;
    height: 0;
    border-top: 2pt solid var(--accent);
}
.cover::after {
    content: "";
    position: absolute;
    top: 33.5mm; left: 22mm; right: 22mm;
    height: 0;
    border-top: 0.5pt solid var(--accent);
}
.cover .eyebrow {
    margin-top: 14mm;
    font-family: var(--font-display);
    font-size: 9pt;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 12mm;
}
.cover h1 {
    font-family: var(--font-display);
    font-size: 26pt;
    line-height: 1.18;
    color: var(--ink-strong);
    margin: 0 0 8mm;
    font-weight: 600;
    max-width: 160mm;
}
.cover h1 em { font-style: italic; color: var(--accent); font-weight: 400; }
.cover .deck {
    font-family: var(--font-display);
    font-style: italic;
    font-size: 13pt;
    line-height: 1.45;
    color: var(--ink-soft);
    max-width: 150mm;
    margin-bottom: 30mm;
}
.cover .meta {
    border-top: 0.4pt solid var(--rule);
    border-bottom: 0.4pt solid var(--rule);
    padding: 8mm 0;
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    row-gap: 6mm; column-gap: 12mm;
    font-family: var(--font-display);
}
.cover .meta .label {
    font-size: 8.5pt;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 2mm;
}
.cover .meta .value {
    font-size: 11pt;
    color: var(--ink-strong);
}
.cover .colophon {
    position: absolute;
    bottom: 24mm; left: 22mm; right: 22mm;
    font-family: var(--font-display);
    font-style: italic;
    font-size: 9pt;
    color: var(--ink-soft);
    border-top: 0.4pt solid var(--rule);
    padding-top: 4mm;
}

.toc-page h2 {
    font-size: 17pt;
    margin: 0 0 8mm;
    border-bottom: 0.6pt solid var(--accent);
    padding-bottom: 3mm;
    color: var(--ink-strong);
    font-weight: 600;
}
.toc-list { list-style: none; padding: 0; margin: 0; }
.toc-list li {
    display: flex; align-items: baseline;
    padding: 4pt 0;
    border-bottom: 0.3pt dotted var(--rule);
    font-family: var(--font-display);
    font-size: 10.5pt;
}
.toc-list .num { color: var(--accent); width: 14mm; }
.toc-list .title { flex: 1; color: var(--ink-strong); }
.toc-list .pg { color: var(--ink-soft); }

h2 {
    font-family: var(--font-display);
    color: var(--ink-strong);
    font-size: 14pt;
    margin-top: 1.4em;
    font-weight: 600;
}
h2 .secnum {
    color: var(--accent);
    font-weight: 600;
    margin-right: 0.4em;
}
h3 {
    font-family: var(--font-display);
    color: var(--ink-strong);
    font-size: 11.5pt;
    font-style: italic;
    font-weight: 600;
}

table thead th { background: transparent; color: var(--ink-strong); }
table tbody tr:nth-child(odd) { background: #f4f6f9; }

figure.plate {
    border-top: 0.4pt solid var(--rule);
    border-bottom: 0.4pt solid var(--rule);
    padding: 8pt 0;
}
figure.plate .main {
    font-family: var(--font-display);
    font-style: italic;
    font-size: 9pt;
    color: var(--ink-soft);
}
figure.plate .sub {
    font-family: var(--font-display);
    color: var(--accent);
    font-style: italic;
}
""",
}


# ---------- HTML wrapper --------------------------------------------------

COVER_HTML = {
    "editorial": """
<section class="cover">
  <div class="ornament"></div>
  <div class="ornament-inner"></div>
  <p class="eyebrow">GEOG70812 · Assessment 2 · 2025–26</p>
  <h1>Spatial Risk Assessment of <em>Nocturnal Heat Risk</em> in Phoenix, Arizona</h1>
  <p class="deck">Integrating hazard, exposure and vulnerability at census-tract resolution to identify where the city's thermal-battery effect intersects with the residents least able to recover from it.</p>
  <div class="meta">
    <div>
      <span class="label">Student ID</span>
      <span class="value">14339293</span>
    </div>
    <div>
      <span class="label">Course</span>
      <span class="value">Spatial Risks &amp; Responses<br/>in the Urban Environment</span>
    </div>
    <div>
      <span class="label">Submission</span>
      <span class="value">Thursday 21 May 2026</span>
    </div>
    <div>
      <span class="label">Word count</span>
      <span class="value">1,997</span>
    </div>
  </div>
  <div class="colophon">The University of Manchester · School of Environment, Education and Development</div>
</section>
""",

    "atlas": """
<section class="cover">
  <div class="grid-corner gc-tl"></div>
  <div class="grid-corner gc-tr"></div>
  <div class="grid-corner gc-bl"></div>
  <div class="grid-corner gc-br"></div>
  <div class="lat-grid"></div>
  <p class="eyebrow">PLATE I · GEOG70812 · ASSESSMENT II</p>
  <p class="coords">33°27′N 112°04′W<br/>WGS-84 · TIGER 2025<br/>387 census tracts</p>
  <h1>Nocturnal Heat Risk<br/><em>Phoenix, Arizona</em></h1>
  <p class="deck">A hazard × exposure × vulnerability assessment of the city that is warmer than its desert by night — and the populations for whom that thermal inversion carries the heaviest mortality burden.</p>
  <div class="scalebar"></div>
  <p class="scalebar-label">0          5          10          20  KILOMETRES</p>
  <div class="meta">
    <div class="field">
      <p class="label">Student</p>
      <p class="value">14339293</p>
    </div>
    <div class="field">
      <p class="label">Words</p>
      <p class="value">1,997</p>
    </div>
    <div class="field">
      <p class="label">Submitted</p>
      <p class="value">21 V 2026</p>
    </div>
    <div class="field">
      <p class="label">Sheets</p>
      <p class="value">I – VII</p>
    </div>
  </div>
</section>
""",

    "clean": """
<section class="cover">
  <p class="eyebrow">GEOG70812 · Spatial Risks &amp; Responses · Assessment 2</p>
  <h1>Spatial Risk Assessment of <em>Nocturnal Heat Risk</em> in Phoenix, Arizona</h1>
  <p class="deck">Integrating hazard, exposure and vulnerability at census-tract resolution.</p>
  <div class="meta">
    <div>
      <p class="label">Student ID</p>
      <p class="value">14339293</p>
    </div>
    <div>
      <p class="label">Submission</p>
      <p class="value">Thursday 21 May 2026, 14:00</p>
    </div>
    <div>
      <p class="label">Word count</p>
      <p class="value">1,997 words</p>
    </div>
    <div>
      <p class="label">Course unit</p>
      <p class="value">Spatial Risks &amp; Responses in the Urban Environment</p>
    </div>
  </div>
  <p class="colophon">The University of Manchester · School of Environment, Education and Development</p>
</section>
""",
}


TOC_HTML = """
<section class="toc-page">
  <h2>Contents</h2>
  <ol class="toc-list">
    <li><span class="num">§ 1</span><span class="title">Introduction</span><span class="pg">3</span></li>
    <li><span class="num">§ 2</span><span class="title">Methodology</span><span class="pg">4</span></li>
    <li><span class="num">§ 3</span><span class="title">Results</span><span class="pg">7</span></li>
    <li><span class="num">§ 4</span><span class="title">Discussion</span><span class="pg">10</span></li>
    <li><span class="num">§ 5</span><span class="title">Recommendations</span><span class="pg">11</span></li>
    <li><span class="num">§ 6</span><span class="title">Conclusion</span><span class="pg">12</span></li>
    <li><span class="num">Refs</span><span class="title">References</span><span class="pg">13</span></li>
    <li><span class="num">Data</span><span class="title">Data acknowledgements</span><span class="pg">15</span></li>
  </ol>
</section>
"""


def add_secnums(html: str) -> str:
    """Wrap '1.', '2.1' etc. inside h2/h3 with span.secnum for styling."""
    def _h2(m):
        title = m.group(1).strip()
        nm = re.match(r"(\d+\.)\s+(.*)", title)
        if not nm:
            return m.group(0)
        return f'<h2><span class="secnum">{nm.group(1)}</span>{nm.group(2)}</h2>'

    def _h3(m):
        title = m.group(1).strip()
        nm = re.match(r"(\d+\.\d+)\s+(.*)", title)
        if not nm:
            return m.group(0)
        return f'<h3><span class="secnum">{nm.group(1)}</span> {nm.group(2)}</h3>'

    html = re.sub(r"<h2>(.*?)</h2>", _h2, html)
    html = re.sub(r"<h3>(.*?)</h3>", _h3, html)
    # mark introduction section for drop-cap
    html = html.replace(
        '<h2><span class="secnum">1.</span>Introduction</h2>',
        '<h2><span class="secnum">1.</span>Introduction</h2><section class="intro">',
        1,
    )
    # close that wrapper before next h2
    html = re.sub(
        r'(<section class="intro">)(.*?)(<h2>)',
        r"\1\2</section>\3",
        html,
        count=1,
        flags=re.DOTALL,
    )
    return html


def build_html(theme: str, body_html: str, refs_html: str, ack_html: str) -> str:
    cover = COVER_HTML[theme]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"/><title>Phoenix Nocturnal Heat Risk</title></head>
<body>
{cover}
{TOC_HTML}
<section class="body">
{body_html}
</section>
<section class="ref-page">
<h2>References</h2>
{refs_html}
</section>
<section class="ack-page">
<h2>Data acknowledgements</h2>
{ack_html}
</section>
</body></html>
"""


# ---------- Build ---------------------------------------------------------

def build(theme: str) -> Path:
    md_text = DRAFT.read_text()
    bib = parse_bib(BIB.read_text())
    _, body_html, ack_html = split_body(md_text)
    body_html = add_secnums(body_html)
    refs_html = build_references_html(bib)
    html_str = build_html(theme, body_html, refs_html, ack_html)

    # Save HTML for debugging
    BUILD.mkdir(parents=True, exist_ok=True)
    html_path = BUILD / f"a2_{theme}.html"
    html_path.write_text(html_str)

    css = CSS(string=COMMON_CSS + "\n" + THEME_CSS[theme])
    out_path = OUT_DIR / f"GEOG70812A2_14339293_{theme}.pdf"
    HTML(string=html_str, base_url=str(ROOT)).write_pdf(
        target=str(out_path), stylesheets=[css]
    )
    return out_path


CANONICAL_THEME = "atlas"


def main(argv: list[str]) -> None:
    targets = argv[1:] or list(THEMES)
    for t in targets:
        if t not in THEMES:
            print(f"unknown theme {t!r}; known: {THEMES}", file=sys.stderr)
            continue
        out = build(t)
        print(f"✓ {t:10s} → {out.relative_to(ROOT)}")
        if t == CANONICAL_THEME:
            canonical = OUT_DIR / "GEOG70812A2_14339293_v2.pdf"
            canonical.write_bytes(out.read_bytes())
            print(f"  ↳ canonical → {canonical.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv)
