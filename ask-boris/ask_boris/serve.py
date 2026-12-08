"""The program that starts the service.

Design task T-14, its later part (docs/design.md, "Deployment and
operations": "Start", "Settings", "The server"). SPEC.md R-039 and R-017
(through the start-up checks of T-12), R-024, R-027 and R-044.

    python -m ask_boris.serve

Run from this folder, in the image. It reads its settings, refuses to
start when the start-up checks say so (`ask_boris.startup`), and then
serves. Nothing is contacted before the first request: the store opens a
connection only for a question, and telemetry's setup makes no call.

What it reads, and nothing else (`READ_SETTINGS`):

- `PLATFORM_ENVIRONMENT`: development or production; anything else is
  refused (T-12).
- `DATABASE_URL`: the serving role's key (C-011, rule C011-8). Never
  printed. The writer's key is never read: the serving process does not
  hold it (S-42).
- `PORT`: where to listen, as the host sets it; 8080 when unset.

and, from the image: the eval set (`evals/eval-set.yaml`), the passages
the build wrote (`build/passages.json`, by `ask_boris.image`) and the
recorded index version (`sources/index-version`), which is the version
served.

The site's one origin is fixed by C-006 (rule C006-2). The retriever's
cut-off and the suggestion a declined result shows are the eval
entry points' own, so that the service answers as the eval set measured.
The service's start time is counted from here (T-11; R-043).
"""

import os
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path

import uvicorn

from ask_boris import evals, image, service, startup
from ask_boris.store import PostgresStore

READ_SETTINGS = ("PLATFORM_ENVIRONMENT", "DATABASE_URL", "PORT")
# Contract C-006, rule C006-2.
SITE_ORIGIN = "https://bok1c4.com"
EVAL_SET = Path("evals") / "eval-set.yaml"
VERSION_FILE = Path("sources") / "index-version"
# docs/design.md, "Details that matter": each query within 5 seconds.
QUERY_SECONDS = 5.0
DEFAULT_PORT = 8080


def main(
    *,
    root: Path = Path("."),
    environ: Mapping[str, str] = os.environ,
    run: Callable = uvicorn.run,
    setup: Callable[[], None] = service.setup_telemetry,
) -> int:
    """Start the service, or say why not and return 2."""
    started = time.monotonic()
    environment = environ.get("PLATFORM_ENVIRONMENT", "")
    address = environ.get("DATABASE_URL")
    if not address:
        return _refused("not set: DATABASE_URL")
    read = {}
    for name, path in (("eval set", EVAL_SET), ("version", VERSION_FILE)):
        try:
            read[name] = (root / path).read_text(encoding="utf-8")
        except OSError:
            return _refused(f"cannot read {path}")
    try:
        passages = image.read(root / image.PASSAGES)
    except (OSError, ValueError):
        return _refused(f"cannot read {image.PASSAGES}")
    try:
        startup.check(environment, read["eval set"], passages)
    except startup.RefusedToStart as refused:
        return _refused(str(refused))

    store = PostgresStore(address, statement_seconds=QUERY_SECONDS)
    settings = service.Settings(
        origins=(SITE_ORIGIN,),
        index_version=read["version"].strip(),
        cutoff=evals.CUTOFF,
        suggestion=evals.SUGGESTION,
    )
    setup()
    app = service.create_app(store, settings, process_started=started)
    run(
        app,
        host="0.0.0.0",
        port=int(environ.get("PORT") or DEFAULT_PORT),
        **service.server_options(),
    )
    return 0


def _refused(reason: str) -> int:
    # Only the reason: never a setting's value.
    print(f"serve: not started: {reason}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
