"""Reading a label set from its file (design task T-17; R-015, R-016).

The file is YAML, read as plain data only, and a key written twice in one
mapping is refused, as for an eval set. Its digest is that of its bytes, so
a measurement names exactly the labels it was made against. The file is
only read: nothing in the harness writes a label (R-016).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

from portfolio_evals import labels
from portfolio_evals.evalset_file import _Loader, _TwiceError


def load(path: Path) -> labels.LabelSet:
    """The label set in `path`, or `labels.LabelSetRefused`."""
    try:
        content = path.read_bytes()
        text = content.decode("utf-8")
    except (OSError, UnicodeError):
        raise labels.LabelSetRefused(["the label set file cannot be read"]) from None
    try:
        data = yaml.load(text, Loader=_Loader)  # noqa: S506 - a SafeLoader subclass
    except _TwiceError:
        raise labels.LabelSetRefused(["a key is written twice in one mapping"]) from None
    except yaml.YAMLError:
        # The parser's message quotes the file; it is not repeated (R-042).
        raise labels.LabelSetRefused(["the file is not valid YAML holding plain data"]) from None
    return labels.check(data, "sha256:" + hashlib.sha256(content).hexdigest())
