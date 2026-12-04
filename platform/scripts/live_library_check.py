"""One live pass through the model library with the DEVELOPMENT keys
(design tasks T-01 and T-16; SPEC R-015, R-017, R-021, R-023, R-024, R-055).

Fact-finding, like confirm.sh: each check makes one real call through
`portfolio_platform.models` (token check, `reserve` at the development count
store, the development gateway, `settle`) and prints what came back. A call
that is refused or fails is a finding, so the script exits 0 unless the
configuration is missing.

It prints no key and no address. The texts it sends are fixed and synthetic;
the answers are cut to 60 characters.
"""

from __future__ import annotations

import base64
import os
import struct
import sys
import time
import zlib

from portfolio_platform import models

NEEDED = (
    "PLATFORM_ENVIRONMENT",
    "PLATFORM_GATEWAY_URL",
    "CLOUDFLARE_GATEWAY_TOKEN",
    "PLATFORM_COUNT_STORE_URL",
    "COUNT_STORE_SECRET",
)


def red_square(side: int = 16) -> str:
    """A red PNG made here, as a data address. Workers AI refuses images
    under 10 pixels each way (seen, OQ-027)."""
    raw = b"".join(b"\x00" + b"\xff\x00\x00" * side for _ in range(side))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode()


def show(name: str, call) -> None:
    print(f"\n== {name}")
    started = time.monotonic()
    try:
        result = call()
    except models.ModelAccessError as error:
        seconds = time.monotonic() - started
        extra = ""
        if isinstance(error, models.LimitReached):
            extra = f" limit={error.limit}"
        if isinstance(error, models.ModelFault):
            extra = f" status={error.status}"
        # The library's messages hold no key, no address and no request text.
        print(f"   raised {type(error).__name__}{extra} after {seconds:.2f}s: {error}")
        return
    seconds = time.monotonic() - started
    usage = result.usage
    print(f"   answered in {seconds:.2f}s by {result.provider} / {result.model}")
    print(
        f"   tokens in {usage.input_tokens}, out {usage.output_tokens}; "
        f"allowance {usage.allowance_amount} {usage.allowance_measure}"
    )
    if isinstance(result, models.Embeddings):
        print(f"   vectors {len(result.vectors)}, each of {len(result.vectors[0])} numbers")
    else:
        text = (result.text or "").replace("\n", " ")[:60]
        print(
            f"   label {result.label}, fell_back {result.fell_back}, "
            f"finish {result.finish_reason}, tool calls {len(result.tool_calls)}"
        )
        print(f"   text: {text!r}")
    print(f"   gateway log id present: {result.gateway_log_id is not None}")


def main() -> int:
    missing = [name for name in NEEDED if not os.environ.get(name)]
    if missing:
        print("live check: not set: " + ", ".join(missing), file=sys.stderr)
        return 2
    if os.environ["PLATFORM_ENVIRONMENT"] != "development":
        print("live check: development only", file=sys.stderr)
        return 2

    say_ok = [{"role": "user", "content": "Reply with the single word: ok"}]
    tool = {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Weather for a city",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
        },
    }
    image = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "What colour is this image? One word."},
                {"type": "image_url", "image_url": {"url": red_square()}},
            ],
        }
    ]

    show("text call, label simple", lambda: models.generate(say_ok))
    show(
        "text call with a tool offered, label medium",
        lambda: models.generate(
            [{"role": "user", "content": "What is the weather in Paris? Use the tool."}],
            tools=[tool],
        ),
    )
    show("text call with an image (metadata image: true)", lambda: models.generate(image))
    show("embedding of two texts", lambda: models.embed(["one short text", "another"]))

    def in_a_question():
        with models.question("192.0.2.1") as q:
            return q.generate(say_ok)

    show("text call inside a question", in_a_question)
    show(
        "a named model (the allowed list is empty: must be InvalidCall)",
        lambda: models.generate(say_ok, model="workers-ai/@cf/ibm-granite/granite-4.0-h-micro"),
    )

    # Give-backs of failed calls run on background threads; let them end.
    models._wait_for_give_backs()
    print("\nlive check: done. Write the findings into platform/OPEN_QUESTIONS.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
