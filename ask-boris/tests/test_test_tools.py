"""The test tools are installed from a lock with hashes (OPEN_QUESTIONS.md, OQ-051).

SPEC.md R-025: a version is deployed only when its tests passed. The tests
are only worth that if the tools that run them are the ones that were
chosen: a package that changed after it was pinned, or one fetched under a
name nobody registered, must fail the install instead of running.
"""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "requirements-test.lock"
_ENTRY = re.compile(r"^([A-Za-z0-9_.-]+)==([^ \\]+)")


def _locked() -> dict[str, tuple[str, int]]:
    """Each package of the lock: its version and how many hashes it carries."""
    found: dict[str, list] = {}
    name = None
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        entry = _ENTRY.match(line)
        if entry:
            name = entry.group(1).lower().replace("_", "-")
            found[name] = [entry.group(2), 0]
        elif name and re.match(r"^\s+--hash=sha256:[0-9a-f]{64}( \\)?$", line):
            found[name][1] += 1
        elif line.strip() and not line.startswith("#"):
            raise AssertionError(f"a line of the lock that is neither a pin nor a hash: {line!r}")
    return {name: (version, hashes) for name, (version, hashes) in found.items()}


def test_r025_every_test_tool_named_by_the_package_is_locked_at_that_version():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    locked = _locked()
    for pin in project["project"]["optional-dependencies"]["dev"]:
        name, version = pin.split("==")
        assert locked[name.lower()][0] == version, pin


def test_r025_every_locked_package_carries_a_hash():
    locked = _locked()
    assert locked
    assert all(hashes >= 1 for _, hashes in locked.values())


def test_r025_the_test_command_installs_nothing_without_a_hash_or_from_an_unnamed_place():
    script = (ROOT / "scripts" / "test.sh").read_text(encoding="utf-8")
    installs = [line.strip() for line in script.splitlines() if line.startswith("pip_install ")]
    assert len(installs) == 4
    for line in installs:
        from_index = "--require-hashes" in line and "--only-binary :all:" in line
        local_only = "--no-index" in line and "--no-deps" in line and "--no-build-isolation" in line
        # Packages from the index are checked against a hash. The local
        # folders, platform's library among them, are never looked up on
        # the index, so no name can be taken there by someone else (OQ-050).
        assert from_index != local_only, line
    assert any("requirements-test.lock" in line for line in installs)
