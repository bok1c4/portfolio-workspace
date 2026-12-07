"""The recorded index version, and the keyless command that writes and
checks it: the rest of design task T-04.

docs/design.md, "Updating the index". SPEC.md R-018 and R-019.

    python -m ask_boris.version_file write
    python -m ask_boris.version_file check

Both read the pin file (`sources/sources.yaml`) and the sources it lists
through the source reader, cut them into passages, and compute the index
version as the updater does: from every passage that is not synthetic and
the embedding model's name. `write` records it in `sources/index-version`;
`check` compares the recorded version with the computed one and fails when
they differ, writing nothing. A changed source, chunking rule or status
rule changes the version, so `check` fails until the file is written
again, which is a visible change in the pull request.

Both also print the estimate of units to embed all of the passages once,
at the embedding rate in platform's configuration file of the same commit
(`platform/config/models.yaml`), and the most units an update may use by
the rule of R-019. A maximum above 750 fails the command: raising it is a
change to the spec.

Both also keep the eval set's expected sources at the pins (S-35). An
expected source (`sources_required`, `sources_allowed`) is a passage's
link, and a link holds its commit. `write` rewrites the commit of every
link in `evals/eval-set.yaml` to its repository's pin; a pattern of
`citations_match` writes the commit as `[0-9a-f]{40}` and is left alone.
`check` fails, writing nothing, when an expected source is not at its
repository's pin, or is not the link of any passage at the pinned
version (a heading renamed, a file moved); that case is mended by hand.
A link of a repository the pin file does not name fails both. `check`
also fails when the eval set's `prepare.max_units` is below the maximum
the rule of R-019 gives, so the stated maximum is raised in the same
change that grows the sources.

No key is read. GitHub is read as the source reader reads it.
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from portfolio_platform import models

from ask_boris import chunker, sources

FOLDER = Path(__file__).resolve().parent.parent
PIN_FILE = FOLDER / "sources" / "sources.yaml"
VERSION_FILE = FOLDER / "sources" / "index-version"
EVAL_SET = FOLDER / "evals" / "eval-set.yaml"
PLATFORM_CONFIG = FOLDER.parent / "platform" / "config" / "models.yaml"
_COMMAND = "python -m ask_boris.version_file write"


class ConfigurationInvalid(ValueError):
    """Platform's configuration holds no usable rate for the embedding model."""


@dataclass(frozen=True)
class Computed:
    version: str
    passages: int
    estimated_units: float
    maximum_units: int
    # Every passage's link, for the eval set's expected sources (S-35).
    links: frozenset[str] = frozenset()


def embedding_rate(config_text: str) -> float:
    """The embedding model's units per million input tokens, from the text
    of platform's configuration file."""
    key = f"workers-ai/{models.EMBEDDING_MODEL}"
    try:
        config = yaml.safe_load(config_text)
    except yaml.YAMLError:
        raise ConfigurationInvalid(
            f"platform's configuration is not valid YAML, so it gives no rate for {key}"
        ) from None
    rates = config.get("rates") if isinstance(config, dict) else None
    rate = rates.get(key) if isinstance(rates, dict) else None
    value = rate.get("in") if isinstance(rate, dict) else None
    if isinstance(value, bool) or not isinstance(value, int | float) or value <= 0:
        raise ConfigurationInvalid(f"platform's configuration gives no rate in for {key}")
    return float(value)


def compute(
    pins: sources.PinFile, github: sources.GitHub, *, units_per_million_tokens: float
) -> Computed:
    """The version, the estimate and the maximum of the pinned sources.

    The estimate is of what production embeds: synthetic sources, which
    exist only in development and are not part of the version, are not
    read. Raises `chunker.MaximumAboveCeiling` when the rule passes 750.
    """
    read = sources.read(pins, github, development=False)
    passages = [passage for source in read for passage in chunker.chunk(source)]
    estimated = chunker.estimate_units(passages, units_per_million_tokens=units_per_million_tokens)
    return Computed(
        version=chunker.index_version(passages, models.EMBEDDING_MODEL),
        passages=len(passages),
        estimated_units=estimated,
        maximum_units=chunker.update_maximum(estimated),
        links=frozenset(passage.url for passage in passages),
    )


# A link to a file of a GitHub repository at a commit, as the chunker
# builds it. A pattern writes its commit as a character class, so it never
# matches here.
_LINK = re.compile(r"https://github\.com/([^/\s\"']+/[^/\s\"']+)/blob/([0-9a-f]{40})/")
_EXPECTED = ("sources_required", "sources_allowed")


class EvalSetInvalid(ValueError):
    """The eval set names a source of a repository the pin file does not hold."""


def _pin_of(pins: sources.PinFile) -> dict[str, str]:
    return {e.repository: e.commit for e in pins.entries if e.repository and e.commit}


def at_pins(text: str, pins: sources.PinFile) -> tuple[str, int]:
    """The eval set's text with every link moved to its repository's pin,
    and how many links it holds (S-35)."""
    pinned = _pin_of(pins)
    count = 0

    def moved(match: re.Match[str]) -> str:
        nonlocal count
        repository = match.group(1)
        if repository not in pinned:
            raise EvalSetInvalid(
                f"the eval set names a source of {repository}, which the pin file does not hold"
            )
        count += 1
        return f"https://github.com/{repository}/blob/{pinned[repository]}/"

    return _LINK.sub(moved, text), count


def _stated_maximum(text: str) -> int | None:
    """The eval set's `prepare.max_units`, if it states one."""
    try:
        eval_set = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    prepare = eval_set.get("prepare") if isinstance(eval_set, dict) else None
    value = prepare.get("max_units") if isinstance(prepare, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def expected_source_problems(text: str, pins: sources.PinFile, links: frozenset[str]) -> list[str]:
    """What is wrong with the eval set's expected sources, if anything (S-35)."""
    try:
        eval_set = yaml.safe_load(text)
    except yaml.YAMLError:
        return ["the eval set is not valid YAML"]
    cases = eval_set.get("cases") if isinstance(eval_set, dict) else None
    pinned = _pin_of(pins)
    problems = []
    for case in cases if isinstance(cases, list) else []:
        expected = case.get("expected") if isinstance(case, dict) else None
        if not isinstance(expected, dict):
            continue
        for key in _EXPECTED:
            for source in expected.get(key) or []:
                link = _LINK.match(str(source))
                where = f"case {case.get('id')}: {source}"
                if link is None:
                    problems.append(f"{where} is not a link at a commit")
                elif link.group(1) not in pinned:
                    problems.append(f"{where} is of a repository the pin file does not hold")
                elif link.group(2) != pinned[link.group(1)]:
                    problems.append(f"{where} is not at its repository's pin")
                elif source not in links and not (
                    "#" not in source and source in {link.split("#", 1)[0] for link in links}
                ):
                    problems.append(f"{where} is the link of no passage at the pin")
    return problems


def main(argv: list[str] | None = None, *, github: sources.GitHub | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ask_boris.version_file",
        description="Write or check the recorded index version (docs/design.md).",
    )
    parser.add_argument("command", choices=["write", "check"])
    parser.add_argument("--pin-file", type=Path, default=PIN_FILE)
    parser.add_argument("--version-file", type=Path, default=VERSION_FILE)
    parser.add_argument("--platform-config", type=Path, default=PLATFORM_CONFIG)
    parser.add_argument("--eval-set", type=Path, default=EVAL_SET)
    args = parser.parse_args(argv)

    try:
        pins = sources.load(args.pin_file.read_text(encoding="utf-8"))
        rate = embedding_rate(args.platform_config.read_text(encoding="utf-8"))
        computed = compute(
            pins,
            github if github is not None else sources.PublicGitHub(),
            units_per_million_tokens=rate,
        )
    except (
        OSError,
        sources.PinFileInvalid,
        sources.SourcesInvalid,
        sources.SourceUnreadable,
        ConfigurationInvalid,
        chunker.MaximumAboveCeiling,
    ) as failure:
        print(f"index version: {failure}", file=sys.stderr)
        return 1

    print(f"index version: {computed.version}")
    print(f"passages: {computed.passages}")
    print(f"estimate: {computed.estimated_units:.1f} units to embed everything once")
    print(
        f"maximum of an update: {computed.maximum_units} units "
        "(one and a half times the estimate, rounded up to the next 50; at most 750)"
    )

    eval_set = args.eval_set.read_text(encoding="utf-8") if args.eval_set.is_file() else None

    if args.command == "write":
        if eval_set is not None:
            try:
                moved, count = at_pins(eval_set, pins)
            except EvalSetInvalid as failure:
                print(f"index version: {failure}", file=sys.stderr)
                return 1
            if moved != eval_set:
                args.eval_set.write_text(moved, encoding="utf-8")
            print(f"eval set: {count} expected sources at the pins")
        args.version_file.parent.mkdir(parents=True, exist_ok=True)
        args.version_file.write_text(computed.version + "\n", encoding="utf-8")
        return 0

    problems = (
        expected_source_problems(eval_set, pins, computed.links) if eval_set is not None else []
    )
    stated = _stated_maximum(eval_set) if eval_set is not None else None
    if stated is not None and stated < computed.maximum_units:
        problems.append(
            f"prepare.max_units is {stated}, below the {computed.maximum_units} units the rule "
            "of R-019 gives for the pinned sources; raise it"
        )
    for problem in problems:
        print(f"eval set: {problem}", file=sys.stderr)
    if problems:
        print(
            f"eval set: run `{_COMMAND}` to move expected sources to the pins; "
            "a source that is no passage's link, and the maximum, are mended by hand",
            file=sys.stderr,
        )

    try:
        recorded = args.version_file.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        print(
            f"index version: no recorded version in {args.version_file}; run `{_COMMAND}`",
            file=sys.stderr,
        )
        return 1
    if recorded != computed.version:
        print(
            f"index version: the recorded version {recorded} differs from the computed "
            f"{computed.version}; run `{_COMMAND}` and commit the file",
            file=sys.stderr,
        )
        return 1
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
