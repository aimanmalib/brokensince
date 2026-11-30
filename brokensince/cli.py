"""Command line entry: brokensince smoke | triage | eval | report | mcp."""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="brokensince")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("smoke", help="one call per SIE task + sandbox on two releases")
    args = parser.parse_args(argv)
    if args.cmd == "smoke":
        from . import smoke
        return smoke.run()
    return 2


if __name__ == "__main__":
    sys.exit(main())
