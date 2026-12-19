"""Command line for a single, explicitly selected Meridian 2.0.0 contract."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__, base23
from .domain_registry import check_domain_availability
from .exceptions import EUIDGovernanceError


def _integer(value: str) -> int:
    if not value.isascii() or not value.isdecimal() or len(value) > 19:
        raise argparse.ArgumentTypeError("supply a positive decimal BIGINT")
    return int(value)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="meridian-euid",
        description="Meridian EUID 2.0.0 only. No issuance or format detection.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (
        ("validate", "Return the original text if valid"),
        ("parse", "Inspect a declared 2.0.0 key as JSON"),
    ):
        reader = commands.add_parser(command, help=help_text, allow_abbrev=False)
        reader.add_argument("euid", help="Exact ASCII payload")

    encoder = commands.add_parser(
        "encode",
        help="Format an allocated integer without issuing it",
        allow_abbrev=False,
    )
    encoder.add_argument("integer", type=_integer)
    checksum = commands.add_parser(
        "compute-check", help="Compute CHECK for three legal fields", allow_abbrev=False
    )
    checksum.add_argument("body")
    for writer in (encoder, checksum):
        writer.add_argument("--site", required=True)
        writer.add_argument("--app", required=True)

    domain = commands.add_parser(
        "domain-check", help="Query an explicit public domain index", allow_abbrev=False
    )
    domain.add_argument("site")
    domain.add_argument("--registry-index", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            print(base23.validate(args.euid))
        elif args.command == "parse":
            parts = base23.parse(args.euid)
            print(
                json.dumps(
                    {
                        "spec_version": base23.SPEC_VERSION,
                        "canonical": parts.canonical,
                        "site": parts.site,
                        "app": parts.app,
                        "body": parts.body,
                        "check": parts.check,
                        "x": str(parts.x),
                    }
                )
            )
        elif args.command == "encode":
            print(base23.format(args.site, args.app, args.integer))
        elif args.command == "compute-check":
            print(base23.check(args.site, args.app, args.body))
        elif args.command == "domain-check":
            result = check_domain_availability(
                args.site, registry_index_path=args.registry_index
            )
            print(result["description"])
            return 0 if result["available"] else 1
    except base23.CodecError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except EUIDGovernanceError as exc:
        print(f"REGISTRY: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
