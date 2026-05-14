"""Convert a .docx to markdown, preserving heading hierarchy, lists, and tables."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from docx import Document
from docx.document import Document as _Document
from docx.oxml.ns import qn
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph


def iter_block_items(parent):
    """Yield paragraphs and tables in document order."""
    if isinstance(parent, _Document):
        parent_elm = parent.element.body
    elif isinstance(parent, _Cell):
        parent_elm = parent._tc
    else:
        raise TypeError(type(parent))

    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)


def paragraph_md(p: Paragraph) -> str:
    style = (p.style.name or "").strip()
    text_parts: list[str] = []
    for run in p.runs:
        t = run.text
        if not t:
            continue
        if run.bold and run.italic:
            t = f"***{t}***"
        elif run.bold:
            t = f"**{t}**"
        elif run.italic:
            t = f"*{t}*"
        text_parts.append(t)
    text = "".join(text_parts).strip()
    if not text:
        return ""

    m = re.match(r"Heading\s+(\d+)", style, re.IGNORECASE)
    if m:
        level = min(int(m.group(1)), 6)
        return f"{'#' * level} {text}"
    if style.lower() in {"title"}:
        return f"# {text}"
    if style.lower() in {"subtitle"}:
        return f"## {text}"

    numpr = p._p.find(qn("w:pPr"))
    is_list = False
    if numpr is not None:
        if numpr.find(qn("w:numPr")) is not None:
            is_list = True
    if is_list or style.lower().startswith("list"):
        ordered = "number" in style.lower()
        bullet = "1." if ordered else "-"
        return f"{bullet} {text}"

    return text


def table_md(t: Table) -> str:
    rows = []
    for row in t.rows:
        cells = [
            " ".join(p.text.strip() for p in cell.paragraphs).replace("|", "\\|").replace("\n", " ")
            for cell in row.cells
        ]
        rows.append(cells)
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    header = rows[0]
    body = rows[1:] if len(rows) > 1 else []
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * width) + " |"]
    for r in body:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def convert(docx_path: Path, out_path: Path) -> None:
    doc = Document(docx_path)
    chunks: list[str] = []
    for block in iter_block_items(doc):
        if isinstance(block, Paragraph):
            md = paragraph_md(block)
            if md:
                chunks.append(md)
        elif isinstance(block, Table):
            md = table_md(block)
            if md:
                chunks.append(md)
    out_path.write_text("\n\n".join(chunks) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} ({len(chunks)} blocks)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    parser.add_argument("out_md", type=Path)
    args = parser.parse_args()
    convert(args.docx, args.out_md)


if __name__ == "__main__":
    main()
