import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import pymupdf
from PIL import Image, ImageDraw

parser = argparse.ArgumentParser()
parser.add_argument("--render-dir", type=Path, required=True)
arguments = parser.parse_args()
arguments.render_dir.mkdir(parents=True, exist_ok=True)
root = Path(__file__).resolve().parents[1]
pdf = root / "docs/rapport.pdf"
document = pymupdf.open(pdf)
checks = []
texts = []
for index, page in enumerate(document):
    text = page.get_text()
    texts.append(text)
    invalid = []
    sizes = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                rect = pymupdf.Rect(span["bbox"])
                sizes.append(span["size"])
                if rect.x0 < -1 or rect.y0 < -1 or rect.x1 > page.rect.width + 1 or rect.y1 > page.rect.height + 1:
                    invalid.append(span["text"])
    images_outside = []
    for image in page.get_images():
        for rect in page.get_image_rects(image[0]):
            if not page.rect.contains(rect):
                images_outside.append(image[0])
    path = arguments.render_dir / f"page-{index + 1:02}.png"
    page.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2)).save(path)
    checks.append({
        "page": index + 1, "orientation": "landscape" if page.rect.width > page.rect.height else "portrait",
        "words": len(text.split()), "rasterImages": len(page.get_images()),
        "minVectorFontPt": round(min(sizes), 2) if sizes else None,
        "textOutsidePage": invalid, "imagesOutsidePage": images_outside
    })
    assert text.strip(), f"Page vide : {index + 1}"
    assert not invalid, f"Texte hors page : {index + 1}: {invalid}"
    assert not images_outside, f"Image hors page : {index + 1}"
text = re.sub(r"\s+", " ", " ".join(texts))
assert len(document) == 18
for value in ["Angular", "Instant", "BigDecimal", "100,01", "PENDING", "EXECUTED", "CANCELED", "skipped", "mTLS", "Google Sheet", "Classroom"]:
    assert value in text, value
for identifier in ["T01", "T02", "T03", "T04", "T05", "T06", "T07"]:
    assert identifier in text, identifier
figures = [int(value) for value in re.findall(r"Figure\s+(\d+)\s*[—-]", text)]
assert sorted(figures) == list(range(1, 13)), figures
for start in range(0, len(document), 3):
    contact = Image.new("RGB", (2280, 1080), "white")
    draw = ImageDraw.Draw(contact)
    for offset, page_number in enumerate(range(start, min(start + 3, len(document)))):
        with Image.open(arguments.render_dir / f"page-{page_number + 1:02}.png") as source:
            source.thumbnail((740, 1030))
            contact.paste(source, (offset * 760 + (740 - source.width) // 2, 30))
        draw.text((offset * 760 + 10, 7), f"Page {page_number + 1}", fill="black")
    contact.save(arguments.render_dir / f"contact-{start // 3 + 1:02}.png")
result = {
    "verifiedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "pdfSha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
    "pages": checks, "figures": figures,
    "checks": ["18 pages non vides", "12 figures présentes", "7 cas métier présents",
               "Aucun texte ni image hors page", "Toutes les pages rendues pour inspection visuelle"],
    "visualReview": "Les images rendues doivent être examinées séparément ; les contrôles géométriques ne prouvent pas seuls la lisibilité."
}
(root / "docs/evidence/audit/layout-check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print("All 18 pages rendered and geometry checked.")
print("Contact sheets:", arguments.render_dir)
