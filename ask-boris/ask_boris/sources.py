"""The pin file and the source reader: the code half of design task T-03.

docs/design.md, "Data" and "Updating the index"; ADR-0003. SPEC.md R-007
and R-017.

The pin file, `sources/sources.yaml`, lists every source with the exact
commit it is read at; the index is built from it and from nothing else.
`load` reads it and refuses one that is not in its form. `read` reads the
sources it lists and returns them as the chunker takes them:

- `repository`: this repository at its pinned commit, the Markdown files
  its patterns include and do not leave out. There is exactly one.
- `profile`: one file of this repository, read at the same pinned commit,
  not at the commit being built (S-36), and indexed as its own kind.
- `synthetic`: files under `ask-boris/evals/synthetic/`, read at the same
  pinned commit, in development only, as this repository's files marked
  synthetic (SPEC.md R-017, S-6). Outside development they are not read.
- `other_repository`: a repository the owner listed, at its pinned commit,
  the Markdown files its patterns include.

Only files whose names end in `.md` are read, whatever a pattern says. A
pattern is a path in which `*` stands for any part of one folder or file
name and `**` for any number of folders. The pages of the site are not
read: how is not designed (task T-18), and an entry for them is refused.

Three checks fail the read (docs/design.md, "Data"): a file read under two
kinds; a file under the synthetic folder read as anything but synthetic;
a pinned commit that is not on its repository's default branch.

GitHub is read through what `read` is given. `PublicGitHub` reads it
without a key and without GitHub's API: each pinned commit as an archive,
and the default branch's history without file contents.
"""

import io
import os
import re
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol

import yaml

from ask_boris import chunker

SYNTHETIC_FOLDER = "ask-boris/evals/synthetic/"

_COMMIT = re.compile(r"[0-9a-f]{40}")
_REPOSITORY = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?/[A-Za-z0-9._-]+")
# The keys an entry of each kind holds; the second set is required.
_KEYS = {
    "repository": (
        {"kind", "repository", "commit", "include", "exclude"},
        {"repository", "commit", "include"},
    ),
    "other_repository": (
        {"kind", "repository", "commit", "include", "exclude"},
        {"repository", "commit", "include"},
    ),
    "profile": ({"kind", "path"}, {"path"}),
    "synthetic": ({"kind", "include"}, {"include"}),
}


class PinFileInvalid(ValueError):
    """The pin file is not in its form. The message says what is wrong."""


class SourcesInvalid(ValueError):
    """One of the reader's three checks failed. The message says which file
    or repository."""


class SourceUnreadable(RuntimeError):
    """A source could not be read. The message names the repository, and
    the file where there is one (SPEC.md R-017)."""


@dataclass(frozen=True)
class Entry:
    """One entry of the pin file."""

    kind: str
    repository: str | None = None
    commit: str | None = None
    include: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    path: str | None = None


@dataclass(frozen=True)
class PinFile:
    entries: tuple[Entry, ...]

    @property
    def repository(self) -> Entry:
        """The entry for this repository; the profile and the synthetic
        sources are read at its commit."""
        return next(e for e in self.entries if e.kind == "repository")


class GitHub(Protocol):
    """What the reader reads GitHub through."""

    def archive(self, repository: str, commit: str) -> dict[str, bytes]:
        """Every regular file of the repository at the commit, by path."""

    def on_default_branch(self, repository: str, commit: str) -> bool:
        """Whether the commit is on the repository's default branch."""


def load(text: str) -> PinFile:
    """The pin file, or `PinFileInvalid` saying what is wrong with it."""
    try:
        document = yaml.safe_load(text)
    except yaml.YAMLError:
        raise PinFileInvalid("the pin file is not valid YAML") from None
    if not isinstance(document, dict) or "sources" not in document:
        raise PinFileInvalid("the pin file holds one key, `sources`: a list of entries")
    unknown = sorted(str(key) for key in document if key != "sources")
    if unknown:
        raise PinFileInvalid(f"the pin file holds only `sources`; unknown: {', '.join(unknown)}")
    if not isinstance(document["sources"], list):
        raise PinFileInvalid("`sources` is a list of entries")

    entries = tuple(_entry(number, raw) for number, raw in enumerate(document["sources"], 1))
    kinds = [entry.kind for entry in entries]
    if kinds.count("repository") != 1:
        raise PinFileInvalid("the pin file has exactly one `repository` entry, for this repository")
    for kind in ("profile", "synthetic"):
        if kinds.count(kind) > 1:
            raise PinFileInvalid(f"the pin file has at most one `{kind}` entry")
    this = next(e.repository for e in entries if e.kind == "repository")
    for entry in entries:
        if entry.kind == "other_repository" and entry.repository == this:
            raise PinFileInvalid(
                f"`other_repository` {entry.repository} is this repository, already pinned"
            )
    return PinFile(entries)


def read(pins: PinFile, github: GitHub, *, development: bool) -> list["chunker.Source"]:
    """The sources the pin file lists, as the chunker takes them, ordered
    by repository and path. Synthetic sources only when `development`."""
    pinned = [e for e in pins.entries if e.kind in ("repository", "other_repository")]
    for entry in pinned:
        if not github.on_default_branch(entry.repository, entry.commit):
            raise SourcesInvalid(
                f"{entry.repository}: the pinned commit {entry.commit} is not on its default branch"
            )
    archives = {(e.repository, e.commit): github.archive(e.repository, e.commit) for e in pinned}
    this = pins.repository

    # Which entry reads which file. Synthetic files are selected in every
    # environment, so that the checks see them, and left out afterwards.
    chosen: dict[tuple[str, str], list[Entry]] = {}
    for entry in pins.entries:
        repository, commit = (
            (entry.repository, entry.commit) if entry.repository else (this.repository, this.commit)
        )
        files = archives[(repository, commit)]
        if entry.kind == "profile":
            if entry.path not in files:
                raise SourceUnreadable(
                    f"{repository}: the profile {entry.path} is not there at {commit}"
                )
            paths = [entry.path]
        else:
            paths = [path for path in files if _selected(path, entry)]
        for path in paths:
            chosen.setdefault((repository, path), []).append(entry)

    for (repository, path), entries in chosen.items():
        if len(entries) > 1:
            kinds = " and ".join(e.kind for e in entries)
            raise SourcesInvalid(f"{repository}: {path} is read as {kinds}; a file has one kind")
        if (
            repository == this.repository
            and path.startswith(SYNTHETIC_FOLDER)
            and entries[0].kind != "synthetic"
        ):
            raise SourcesInvalid(
                f"{repository}: {path} is under the synthetic folder and is read as "
                f"{entries[0].kind}; it may be read only as synthetic"
            )

    read_sources = []
    for (repository, path), (entry,) in sorted(chosen.items()):
        if entry.kind == "synthetic" and not development:
            continue
        commit = entry.commit or this.commit
        data = archives[(repository, commit)][path]
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise SourceUnreadable(f"{repository}: {path} is not UTF-8 text") from None
        read_sources.append(
            chunker.Source(
                # A synthetic file is a file of this repository, marked (S-6).
                kind="repository" if entry.kind == "synthetic" else entry.kind,
                repository=repository,
                commit=commit,
                path=path,
                text=text,
                synthetic=entry.kind == "synthetic",
            )
        )
    return read_sources


class PublicGitHub:
    """Reads public repositories on GitHub with no key and not through its
    API, whose limit for unauthenticated callers shared runners can use up
    (docs/design.md, "Updating the index")."""

    def __init__(
        self,
        *,
        archive_base: str = "https://codeload.github.com",
        git_base: str = "https://github.com",
        timeout: float = 120.0,
    ) -> None:
        self.archive_base = archive_base
        self.git_base = git_base
        self.timeout = timeout

    def archive(self, repository: str, commit: str) -> dict[str, bytes]:
        """The archive of the commit. Its top folder is dropped, and only
        regular files are kept: a link in an archive is never followed."""
        address = f"{self.archive_base}/{repository}/tar.gz/{commit}"
        try:
            with urllib.request.urlopen(address, timeout=self.timeout) as response:
                data = response.read()
            files = {}
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
                for member in archive:
                    if not member.isfile():
                        continue
                    _, _, path = member.name.partition("/")
                    extracted = archive.extractfile(member)
                    if path and extracted is not None:
                        files[path] = extracted.read()
            return files
        except (OSError, tarfile.TarError, urllib.error.URLError):
            raise SourceUnreadable(
                f"{repository}: its archive at {commit} cannot be read"
            ) from None

    def on_default_branch(self, repository: str, commit: str) -> bool:
        """Whether the commit is in the history of the default branch. That
        history is fetched without file contents."""
        environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        with tempfile.TemporaryDirectory() as folder:
            history = os.path.join(folder, "history.git")
            try:
                subprocess.run(
                    [
                        "git",
                        "-c",
                        "credential.helper=",
                        "clone",
                        "--quiet",
                        "--bare",
                        "--single-branch",
                        "--no-tags",
                        "--filter=blob:none",
                        f"{self.git_base}/{repository}.git",
                        history,
                    ],
                    check=True,
                    capture_output=True,
                    env=environment,
                    timeout=self.timeout,
                )
            except (OSError, subprocess.SubprocessError):
                raise SourceUnreadable(f"{repository}: its history cannot be read") from None
            found = subprocess.run(
                ["git", "-C", history, "merge-base", "--is-ancestor", commit, "HEAD"],
                capture_output=True,
                env=environment,
                timeout=self.timeout,
            )
            # 0: an ancestor; 1: not one; anything else: the commit is not
            # in that history at all.
            return found.returncode == 0


def _entry(number: int, raw) -> Entry:
    where = f"entry {number}"
    if not isinstance(raw, dict):
        raise PinFileInvalid(f"{where} is not a mapping")
    kind = raw.get("kind")
    if kind == "site":
        raise PinFileInvalid(
            f"{where}: the site's pages are not read yet; how is open (design task T-18)"
        )
    if kind not in _KEYS:
        raise PinFileInvalid(f"{where}: unknown kind {kind!r}; one of {', '.join(sorted(_KEYS))}")
    allowed, required = _KEYS[kind]
    unknown = sorted(str(key) for key in raw if key not in allowed)
    if unknown:
        raise PinFileInvalid(f"{where} ({kind}): unknown keys: {', '.join(unknown)}")
    missing = sorted(required - set(raw))
    if missing:
        raise PinFileInvalid(f"{where} ({kind}): missing: {', '.join(missing)}")

    repository = raw.get("repository")
    if repository is not None and (
        not isinstance(repository, str) or not _REPOSITORY.fullmatch(repository)
    ):
        raise PinFileInvalid(f"{where}: repository {repository!r} is not in the form owner/name")
    commit = raw.get("commit")
    if commit is not None and (not isinstance(commit, str) or not _COMMIT.fullmatch(commit)):
        raise PinFileInvalid(f"{where}: commit {commit!r} is not a full commit of 40 hex digits")
    include = _patterns(where, "include", raw.get("include", []))
    exclude = _patterns(where, "exclude", raw.get("exclude", []))
    if "include" in required and not include:
        raise PinFileInvalid(f"{where} ({kind}): include lists at least one pattern")
    if kind == "synthetic" and any(not p.startswith(SYNTHETIC_FOLDER) for p in include):
        raise PinFileInvalid(f"{where}: a synthetic entry reads only under {SYNTHETIC_FOLDER}")
    path = raw.get("path")
    if kind == "profile" and (not isinstance(path, str) or not path.endswith(".md")):
        raise PinFileInvalid(f"{where}: the profile's path is a Markdown file of this repository")
    return Entry(kind, repository, commit, include, exclude, path)


def _patterns(where: str, key: str, value) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(p, str) and p for p in value):
        raise PinFileInvalid(f"{where}: {key} is a list of path patterns")
    return tuple(value)


def _selected(path: str, entry: Entry) -> bool:
    return (
        path.endswith(".md")
        and any(_glob(p).fullmatch(path) for p in entry.include)
        and not any(_glob(p).fullmatch(path) for p in entry.exclude)
    )


def _glob(pattern: str) -> re.Pattern[str]:
    parts = pattern.split("/")
    regex = []
    for index, part in enumerate(parts):
        last = index == len(parts) - 1
        if part == "**":
            regex.append(".*" if last else "(?:[^/]+/)*")
            continue
        regex.append(
            "".join("[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c) for c in part)
        )
        if not last:
            regex.append("/")
    return re.compile("".join(regex))
