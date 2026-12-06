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

No key is read. GitHub is read as the source reader reads it.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from portfolio_platform import models

from ask_boris import chunker, sources

FOLDER = Path(__file__).resolve().parent.parent
PIN_FILE = FOLDER / "sources" / "sources.yaml"
VERSION_FILE = FOLDER / "sources" / "index-version"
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
    )


def main(argv: list[str] | None = None, *, github: sources.GitHub | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ask_boris.version_file",
        description="Write or check the recorded index version (docs/design.md).",
    )
    parser.add_argument("command", choices=["write", "check"])
    parser.add_argument("--pin-file", type=Path, default=PIN_FILE)
    parser.add_argument("--version-file", type=Path, default=VERSION_FILE)
    parser.add_argument("--platform-config", type=Path, default=PLATFORM_CONFIG)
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

    if args.command == "write":
        args.version_file.parent.mkdir(parents=True, exist_ok=True)
        args.version_file.write_text(computed.version + "\n", encoding="utf-8")
        return 0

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
    return 0


if __name__ == "__main__":
    sys.exit(main())
