"""A full invoice page through the model library with the DEVELOPMENT keys
(SPEC R-055, C-009's C009-6; asked by `doc-intake`, its OQ-011 (a); platform
OQ-094).

Fact-finding, like live_library_check.py: one synthetic A4 invoice, made in
the repository (`fixtures/invoice-scan.png`, 150 dpi, and a skewed, noisy
JPEG copy), is sent through `portfolio_platform.models.generate` with an
image part, in the address forms a caller might use, and asked for its
fields as JSON. For each call it prints the image's pixel and file size, the
outcome, the provider and model, the tokens and the units counted, and the
first 400 characters of the answer. A refused or failed call is a finding,
so the script exits 0 unless the configuration is missing.

It prints no key and no address of a service. The document is synthetic.
"""

from __future__ import annotations

import base64
import os
import struct
import sys
import time
from pathlib import Path

from portfolio_platform import models

NEEDED = (
    "PLATFORM_ENVIRONMENT",
    "PLATFORM_GATEWAY_URL",
    "CLOUDFLARE_GATEWAY_TOKEN",
    "PLATFORM_COUNT_STORE_URL",
    "COUNT_STORE_SECRET",
)
HERE = Path(__file__).resolve().parent / "fixtures"
PUBLIC = (
    "https://raw.githubusercontent.com/bok1c4/portfolio-workspace/main/"
    "platform/scripts/fixtures/invoice-scan.png"
)
ASK = (
    "This is a scanned supplier invoice. Return only JSON with the keys "
    "vendor_name, invoice_number, invoice_date, due_date, currency, "
    "lines (each with description, quantity, unit_price, tax_rate, amount), "
    "subtotal, tax_total, total. Use numbers for amounts."
)


def size_of(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = struct.unpack(">II", raw[16:24])
    else:  # JPEG: read the first start-of-frame marker
        i, width, height = 2, 0, 0
        while i < len(raw):
            marker, length = raw[i + 1], int.from_bytes(raw[i + 2 : i + 4], "big")
            if marker in (0xC0, 0xC1, 0xC2):
                height, width = struct.unpack(">HH", raw[i + 5 : i + 9])
                break
            i += 2 + length
    return f"{width}x{height} px, {len(raw)} bytes"


def data_address(path: Path, kind: str) -> str:
    return f"data:image/{kind};base64," + base64.b64encode(path.read_bytes()).decode()


def ask(name: str, address: str, about: str) -> None:
    print(f"\n== {name}\n   image: {about}")
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": ASK},
                {"type": "image_url", "image_url": {"url": address}},
            ],
        }
    ]
    started = time.monotonic()
    try:
        result = models.generate(messages)
    except models.ModelAccessError as error:
        extra = ""
        if isinstance(error, models.LimitReached):
            extra = f" limit={error.limit}"
        if isinstance(error, models.ModelFault):
            extra = f" status={error.status}"
        print(f"   raised {type(error).__name__}{extra} after {time.monotonic() - started:.2f}s: {error}")
        return
    usage = result.usage
    print(f"   answered in {time.monotonic() - started:.2f}s by {result.provider} / {result.model}")
    print(
        f"   tokens in {usage.input_tokens}, out {usage.output_tokens}; "
        f"allowance {usage.allowance_amount} {usage.allowance_measure}; "
        f"fell_back {result.fell_back}, finish {result.finish_reason}"
    )
    print("   text: " + repr((result.text or "").replace("\n", " ")[:400]))


def main() -> int:
    missing = [name for name in NEEDED if not os.environ.get(name)]
    if missing:
        print("image check: not set: " + ", ".join(missing), file=sys.stderr)
        return 2
    if os.environ["PLATFORM_ENVIRONMENT"] != "development":
        print("image check: development only", file=sys.stderr)
        return 2
    png, jpg = HERE / "invoice-scan.png", HERE / "invoice-scan-degraded.jpg"
    ask("A4 invoice, PNG as a data address", data_address(png, "png"), size_of(png))
    ask("A4 invoice, skewed and noisy JPEG as a data address", data_address(jpg, "jpeg"), size_of(jpg))
    ask("A4 invoice, PNG by its public https address", PUBLIC, size_of(png) + ", fetched by the provider")
    models._wait_for_give_backs()
    print("\nimage check: done. Expected: INV-2026-0417, 2026-11-18, 2026-12-18, GBP, 5 lines, 199.99, 38.40, 238.39.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
