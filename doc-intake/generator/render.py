"""Renders the fixed set from its records (R-002 to R-004; ADR-0003).

Each record becomes, by its `form`:

- `pdf`: `<id>.pdf`, with a text layer, and `<id>-p1.png`, its page as the
  image the reader sends (ADR-0001);
- `scan`: `<id>-p1.jpg` only, a lightly noised greyscale scan;
- `degraded_scan`: `<id>-p1.jpg` only, skewed, noisier and lower in
  contrast.

Every page is A4 at 150 dpi, 1240 by 1754 pixels, the size `platform`
checked (OQ-011). Three layouts, `a`, `b` and `c`, differ in where things
are, in their labels and in how dates and amounts are written.

Nothing here varies between runs: ReportLab writes PDFs in its invariant
mode, with no date or random id, and the noise comes from a generator
seeded by the record's id. So a second run gives the same bytes, which a
test checks.

Run from this project's folder:

    python -m generator.render
"""

import random
import sys
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import pypdfium2
import yaml
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from generator import records

DOCUMENTS = Path(__file__).resolve().parent.parent / "documents"
SIZE = (1240, 1754)
SCALE = 150 / 72
BUYER = ("Portfolio Demo Company", "1 Example Street", "Utrecht, Netherlands")
NL_CITIES = ("Utrecht", "Zwolle", "Delft", "Haarlem")
BE_CITIES = ("Gent", "Leuven", "Mechelen", "Hasselt")
STREETS = ("Industrieweg", "Havenkade", "Stationsstraat", "Kanaaldijk")
MANIFEST_HEADER = """\
# The fixed set of doc-intake (SPEC.md R-001 to R-004): every document, its
# form, its layout and its files. Written by generator/render.py from
# data/records/: do not edit by hand.
"""


# How each layout writes a date and an amount.


def format_date(layout: str, value: str) -> str:
    d = date.fromisoformat(value)
    if layout == "a":
        return d.isoformat()
    if layout == "b":
        return f"{d.day} {d.strftime('%B')} {d.year}"
    return d.strftime("%d.%m.%Y")


def format_amount(layout: str, value: Decimal, currency: str) -> str:
    if layout == "a":
        return f"{value:,.2f}"
    if layout == "b":
        return f"{currency} {value:.2f}"
    european = f"{value:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{european} {currency}"


def _address(vendor: dict) -> tuple[str, str]:
    n = sum(map(ord, vendor["name"])) + sum(map(ord, vendor["vat"]))
    cities = NL_CITIES if vendor["country"] == "NL" else BE_CITIES
    country = "Netherlands" if vendor["country"] == "NL" else "Belgium"
    return f"{STREETS[n % 4]} {n % 90 + 3}", f"{cities[(n // 4) % 4]}, {country}"


def printed_values(record: dict) -> list[str]:
    """Values the document states as text, written as its layout writes
    them. A PDF's text layer must hold each (R-002)."""
    layout, currency = record["layout"], record["currency"]
    vendor = records.vendor(record)
    values = [vendor["name"], format_date(layout, record["bill_date"]), currency]
    if record.get("vat_printed", True):
        values.append(vendor["vat"])
    if record["bill_reference"] is not None:
        values.append(record["bill_reference"])
    if record.get("due_date"):
        values.append(format_date(layout, record["due_date"]))
    stated = records.stated_totals(record)
    values += [format_amount(layout, stated[k], currency) for k in ("untaxed", "tax", "total")]
    values += [line["description"] for line in record["lines"]]
    return values


# Drawing. Each layout returns the box of every header value it drew, in
# points from the page's bottom left, so that a planted `unreadable` can be
# covered on the scan.


class _Page:
    def __init__(self, canvas: Canvas, font: str, bold: str):
        self.c, self.font, self.bold, self.boxes = canvas, font, bold, {}

    def text(self, x, y, s, size=10, bold=False, right=False, field=None):
        name = self.bold if bold else self.font
        self.c.setFont(name, size)
        width = self.c.stringWidth(s, name, size)
        left = x - width if right else x
        self.c.drawString(left, y, s)
        if field:
            self.boxes[field] = (left - 2, y - 3, left + width + 2, y + size + 1)


def _lines_table(p: _Page, record: dict, top: float, columns, header: tuple[str, ...]):
    layout, currency = record["layout"], record["currency"]
    c = p.c
    for (x, right), title in zip(columns, header, strict=True):
        p.text(x, top, title, 9, bold=True, right=right)
    c.line(50, top - 6, 545, top - 6)
    y = top - 22
    for line in record["lines"]:
        amount = records._cents(Decimal(line["quantity"]) * Decimal(line["unit_price"]))
        cells = (
            line["description"],
            line["quantity"],
            format_amount(layout, Decimal(line["unit_price"]), currency),
            f"{line['tax_rate']}%",
            format_amount(layout, amount, currency),
        )
        if layout == "c":
            cells = (cells[1], cells[0], cells[2], cells[3], cells[4])
        for (x, right), cell in zip(columns, cells, strict=True):
            p.text(x, y, cell, 9, right=right)
        y -= 18
    c.line(50, y + 8, 545, y + 8)
    return y - 10


def _totals(p: _Page, record: dict, y: float, labels: tuple[str, str, str]):
    stated = records.stated_totals(record)
    for label, key in zip(labels, ("untaxed", "tax", "total"), strict=True):
        bold = key == "total"
        p.text(400, y, label, 10, bold=bold, right=True)
        value = format_amount(record["layout"], stated[key], record["currency"])
        p.text(545, y, value, 10, bold=bold, right=True, field=key)
        y -= 16


def _vendor_lines(record: dict) -> list[str]:
    vendor = records.vendor(record)
    lines = [vendor["name"], *_address(vendor)]
    if record.get("vat_printed", True):
        lines.append(f"VAT {vendor['vat']}")
    return lines


def _layout_a(p: _Page, record: dict):
    vendor = _vendor_lines(record)
    p.text(50, 780, vendor[0], 16, bold=True, field="vendor_name")
    for i, s in enumerate(vendor[1:]):
        p.text(50, 762 - 14 * i, s, 10, field="vendor_vat" if s.startswith("VAT") else None)
    p.text(545, 780, "INVOICE", 20, bold=True, right=True)
    y = 740
    rows = []
    if record["bill_reference"] is not None:
        rows.append(("Invoice number", record["bill_reference"], "bill_reference"))
    rows.append(("Invoice date", format_date("a", record["bill_date"]), "bill_date"))
    if record.get("due_date"):
        rows.append(("Due date", format_date("a", record["due_date"]), "due_date"))
    rows.append(("Currency", record["currency"], "currency"))
    for label, value, field in rows:
        p.text(400, y, label, 10, right=True)
        p.text(545, y, value, 10, right=True, field=field)
        y -= 15
    p.text(50, 680, "Bill to", 9, bold=True)
    for i, s in enumerate(BUYER):
        p.text(50, 666 - 13 * i, s, 10)
    columns = ((50, False), (330, True), (400, True), (450, True), (545, True))
    y = _lines_table(p, record, 600, columns, ("Description", "Qty", "Unit price", "VAT", "Amount"))
    _totals(p, record, y - 10, ("Subtotal", "VAT", "Total"))
    p.text(50, 80, "Payment by bank transfer within 30 days. Thank you for your business.", 8)


def _layout_b(p: _Page, record: dict):
    vendor = _vendor_lines(record)
    p.text(545, 790, vendor[0], 14, bold=True, right=True, field="vendor_name")
    for i, s in enumerate(vendor[1:]):
        field = "vendor_vat" if s.startswith("VAT") else None
        p.text(545, 774 - 13 * i, s, 9, right=True, field=field)
    p.text(50, 790, "Tax invoice", 22, bold=True)
    p.c.rect(50, 660, 250, 90)
    y = 732
    rows = []
    if record["bill_reference"] is not None:
        rows.append(("Invoice no.", record["bill_reference"], "bill_reference"))
    rows.append(("Date", format_date("b", record["bill_date"]), "bill_date"))
    if record.get("due_date"):
        rows.append(("Payment due", format_date("b", record["due_date"]), "due_date"))
    for label, value, field in rows:
        p.text(60, y, label, 10, bold=True)
        p.text(150, y, value, 10, field=field)
        y -= 18
    p.text(330, 732, "Customer", 9, bold=True)
    for i, s in enumerate(BUYER):
        p.text(330, 718 - 13 * i, s, 10)
    columns = ((50, False), (320, True), (400, True), (450, True), (545, True))
    y = _lines_table(p, record, 610, columns, ("Item", "Quantity", "Price", "Tax", "Line total"))
    _totals(p, record, y - 10, ("Net", "Tax", "Amount due"))
    p.text(50, 80, f"All amounts in {record['currency']}.", 8)


def _layout_c(p: _Page, record: dict):
    vendor = _vendor_lines(record)
    p.text(50, 790, vendor[0], 13, bold=True, field="vendor_name")
    p.text(50, 775, " | ".join(vendor[1:]), 8, field="vendor_vat")
    p.c.line(50, 765, 545, 765)
    rows = []
    if record["bill_reference"] is not None:
        rows.append(("Ref.", record["bill_reference"], "bill_reference"))
    rows.append(("Date of issue", format_date("c", record["bill_date"]), "bill_date"))
    if record.get("due_date"):
        rows.append(("Due", format_date("c", record["due_date"]), "due_date"))
    x = 50
    for label, value, field in rows:
        p.text(x, 745, label, 8, bold=True)
        p.text(x, 732, value, 10, field=field)
        x += 150
    p.text(545, 745, "INVOICE", 14, bold=True, right=True)
    p.text(50, 700, "To: " + ", ".join(BUYER), 9)
    columns = ((50, False), (85, False), (420, True), (465, True), (545, True))
    y = _lines_table(p, record, 660, columns, ("Qty", "Description", "Unit", "VAT", "Total"))
    _totals(p, record, y - 10, ("Total excl. VAT", "VAT", "Total incl. VAT"))


LAYOUTS = {
    "a": (_layout_a, "Helvetica", "Helvetica-Bold"),
    "b": (_layout_b, "Helvetica", "Helvetica-Bold"),
    "c": (_layout_c, "Courier", "Courier-Bold"),
}


def render_pdf(record: dict) -> tuple[bytes, dict]:
    """The record's PDF, and the boxes of the values it drew."""
    out = BytesIO()
    canvas = Canvas(out, pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle(f"Invoice {record['id']}")
    canvas.setAuthor("doc-intake synthetic fixed set")
    draw, font, bold = LAYOUTS[record["layout"]]
    page = _Page(canvas, font, bold)
    draw(page, record)
    canvas.showPage()
    canvas.save()
    return out.getvalue(), page.boxes


def _page_image(pdf: bytes) -> Image.Image:
    document = pypdfium2.PdfDocument(pdf)
    image = document[0].render(scale=SCALE, grayscale=True).to_pil().convert("L")
    document.close()
    return image.crop((0, 0, *SIZE)) if image.size != SIZE else image


def _cover(image: Image.Image, box: tuple, rng: random.Random) -> Image.Image:
    """A smudge over a value, so that it cannot be read (planted
    `unreadable`)."""
    x0, y0, x1, y1 = box
    left, right = x0 * SCALE - 3, x1 * SCALE + 3
    top, bottom = SIZE[1] - y1 * SCALE - 2, SIZE[1] - y0 * SCALE + 2
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((left, top, right, bottom), radius=8, fill=60)
    for _ in range(30):
        cx, cy = rng.uniform(left + 6, right - 6), rng.uniform(top + 4, bottom - 4)
        r = rng.uniform(3, 7)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rng.randint(35, 85))
    return image


def _noise(image: Image.Image, rng: random.Random, amount: float) -> Image.Image:
    noise = Image.frombytes("L", image.size, rng.randbytes(image.size[0] * image.size[1]))
    return Image.blend(image, noise, amount)


def _scan(image: Image.Image, rng: random.Random, degraded: bool) -> bytes:
    if degraded:
        image = image.rotate(1.3, resample=Image.Resampling.BICUBIC, fillcolor=255)
        image = ImageEnhance.Contrast(image).enhance(0.7)
        image = _noise(image, rng, 0.12).filter(ImageFilter.GaussianBlur(0.9))
        quality = 55
    else:
        image = _noise(image, rng, 0.05).filter(ImageFilter.GaussianBlur(0.5))
        quality = 82
    out = BytesIO()
    image.save(out, format="JPEG", quality=quality, optimize=False)
    return out.getvalue()


def render_record(record: dict) -> dict[str, bytes]:
    """The files of one document, by name."""
    rid = record["id"]
    pdf, boxes = render_pdf(record)
    rng = random.Random(rid)
    image = _page_image(pdf)
    planted = record["planted"] or {}
    if planted.get("kind") == "unreadable":
        image = _cover(image, boxes[planted["field"]], rng)
    if record["form"] == "pdf":
        out = BytesIO()
        image.save(out, format="PNG", optimize=False)
        return {f"{rid}.pdf": pdf, f"{rid}-p1.png": out.getvalue()}
    return {f"{rid}-p1.jpg": _scan(image, rng, record["form"] == "degraded_scan")}


def render_all(all_records: list[dict], folder: Path) -> None:
    """Writes every document and the manifest into `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    manifest = []
    for record in all_records:
        files = render_record(record)
        for name, content in files.items():
            (folder / name).write_bytes(content)
        manifest.append(
            {
                "id": record["id"],
                "form": record["form"],
                "layout": record["layout"],
                "files": list(files),
            }
        )
    text = MANIFEST_HEADER + yaml.safe_dump({"documents": manifest}, sort_keys=False)
    (folder / "manifest.yaml").write_text(text, encoding="utf-8")


def main() -> None:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCUMENTS
    render_all(records.load_all(), folder)


if __name__ == "__main__":
    main()
