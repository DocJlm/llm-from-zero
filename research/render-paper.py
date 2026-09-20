"""Render a cached primary PDF for visual reading; rendering is not reading."""
import argparse
from pathlib import Path

import pypdfium2 as pdfium

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("name")
parser.add_argument("--pages", type=int, nargs="+")
args = parser.parse_args()
if not args.name or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in args.name):
    raise ValueError("use a simple lowercase cache label")
directory = Path(__file__).resolve().parents[1] / ".references/papers" / args.name
pdf = pdfium.PdfDocument(directory / "source.pdf")
pages = args.pages or range(1, len(pdf) + 1)
for number in pages:
    if not 1 <= number <= len(pdf):
        raise ValueError(f"page {number} is outside PDF")
    page = pdf[number - 1]
    bitmap = page.render(scale=1.6)
    bitmap.to_pil().save(directory / f"page-{number:03}.png")
    bitmap.close()
    page.close()
pdf.close()
print(f"Rendered {len(pages)} pages of {args.name}; no reading status changed.")
