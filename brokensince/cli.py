"""Command line entry: brokensince smoke | triage | eval | report | mcp."""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="brokensince")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("smoke", help="one call per SIE task + sandbox on two releases")
    t = sub.add_parser("triage", help="triage one GitHub issue (number or URL)")
    t.add_argument("issue")
    t.add_argument("--arm", choices=["A", "B"], default="B")
    t.add_argument("--fixed-in", default=None, help="known fixing release, to prove pass-after-fix")
    t.add_argument("--no-bisect", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "smoke":
        from . import smoke
        return smoke.run()
    if args.cmd == "triage":
        import json
        import re

        from . import pipeline
        num = int(re.findall(r"(\d+)$", args.issue.rstrip("/"))[0])
        res = pipeline.triage_issue(num, args.arm, fixed_in=args.fixed_in, bisect_on=not args.no_bisect)
        brief = {k: res.get(k) for k in ("issue", "arm", "verdict", "reported_version", "fixed_in", "checks", "seconds")}
        brief["tokens"] = {k: (res.get("agent") or {}).get(k) for k in ("tokens_in", "tokens_out", "turns")}
        print(json.dumps(brief, indent=1, default=str))
        print("run dir:", res["run_dir"])
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
