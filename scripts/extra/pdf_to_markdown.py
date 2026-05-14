"""Extract text + embedded images from a PDF into an agent-friendly bundle.

Output layout:
    <out_dir>/
        content.md          # text in reading order with image placeholders
        manifest.json       # list of images with page, dims, nearby text
        images/
            page-01-img-01.png
            ...
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import fitz


def extract(pdf_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    images_dir = out_dir / "images"
    images_dir.mkdir(exist_ok=True)

    doc = fitz.open(pdf_path)
    md_lines: list[str] = [f"# {pdf_path.stem}", ""]
    manifest: list[dict] = []

    for page_idx, page in enumerate(doc, start=1):
        md_lines.append(f"## Page {page_idx}")
        md_lines.append("")

        text = page.get_text("text").strip()
        if text:
            md_lines.append(text)
            md_lines.append("")

        page_text_for_caption = text.replace("\n", " ")

        for img_idx, img in enumerate(page.get_images(full=True), start=1):
            xref = img[0]
            base = doc.extract_image(xref)
            ext = base["ext"]
            img_bytes = base["image"]
            width = base.get("width")
            height = base.get("height")

            name = f"page-{page_idx:02d}-img-{img_idx:02d}.{ext}"
            (images_dir / name).write_bytes(img_bytes)

            md_lines.append(f"![{name}](images/{name})")
            md_lines.append("")

            manifest.append(
                {
                    "file": f"images/{name}",
                    "page": page_idx,
                    "width": width,
                    "height": height,
                    "ext": ext,
                    "page_text_excerpt": page_text_for_caption[:300],
                }
            )

    (out_dir / "content.md").write_text("\n".join(md_lines), encoding="utf-8")
    (out_dir / "manifest.json").write_text(
        json.dumps(
            {
                "source_pdf": pdf_path.name,
                "page_count": doc.page_count,
                "image_count": len(manifest),
                "images": manifest,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Wrote {out_dir/'content.md'}")
    print(f"Extracted {len(manifest)} images to {images_dir}")
    print(f"Manifest: {out_dir/'manifest.json'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("out_dir", type=Path)
    args = parser.parse_args()
    extract(args.pdf, args.out_dir)


if __name__ == "__main__":
    main()
