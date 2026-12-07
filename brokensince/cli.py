"""Command line entry: brokensince smoke | triage | verify | approve | locate | eval | report | mcp."""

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
    v = sub.add_parser("verify", help="re-run one committed result in the sandbox: docker + PyPI only, no API key")
    v.add_argument("issue", nargs="?")
    v.add_argument("--all", dest="all_proven", action="store_true",
                   help="every proven arm B result (published run + open queue); writes eval/results/verify-<date>/")
    v.add_argument("--open", dest="open_queue", action="store_true", help="look in this week's open queue, not the eval run")
    v.add_argument("--stamp", default=None, help="results folder under eval/results/ (default: the published run)")
    ap = sub.add_parser("approve", help="human gate: after you type yes, the proven failing test becomes one commit on a "
                        "LOCAL pandas branch (nothing sent to GitHub)")
    ap.add_argument("issue")
    ap.add_argument("--open", dest="open_queue", action="store_true", help="look in this week's open queue, not the eval run")
    ap.add_argument("--stamp", default=None, help="results folder under eval/results/ (default: the published run)")
    ap.add_argument("--out", default=None, help="folder for the decision log, screen and patch (default: cache/approve/)")
    e = sub.add_parser("eval", help="run arm A or B over a frozen set (resumable)")
    e.add_argument("--set", dest="set_name", choices=["dev", "set", "control", "control2"], required=True)
    e.add_argument("--arm", choices=["A", "B"], required=True)
    e.add_argument("--out", default=None, help="results stamp folder to create or resume")
    e.add_argument("--limit", type=int, default=None)
    e.add_argument("--only", default=None, help="comma-separated issue numbers")
    e.add_argument("--max-minutes", type=float, default=85)
    s = sub.add_parser("summary", help="recompute summary.md for a results stamp folder")
    s.add_argument("stamp")
    rp = sub.add_parser("report", help="build the static report site into site/ from eval/results/")
    rp.add_argument("--stamp", default=None)
    cb = sub.add_parser("calibrate", help="gate calibration on a separate set (D16): build | run | report")
    cb.add_argument("action", choices=["build", "run", "report"])
    x = sub.add_parser("extract-check", help="SIE Extract only over frozen sets: whole text vs split items (D18)")
    x.add_argument("sets", nargs="+", choices=["dev", "set", "control"])
    dv = sub.add_parser("dup-eval", help="duplicate search alone, no Claude (J3): build | run | paired")
    dv.add_argument("action", choices=["build", "run", "paired"])
    c2 = sub.add_parser("control2", help="second control set, n = 40 (JB9): build (freeze) | paired (McNemar with the first)")
    c2.add_argument("action", choices=["build", "paired"])
    c2.add_argument("--stamp", default=None, help="results folder of the control2 run (paired)")
    sub.add_parser("culprit", help="rank commits between the dated release pair for each proven regression (J11)")
    sub.add_parser("live", help="demo case 3: open issues from eval/live-candidates.json on the latest release")
    oq = sub.add_parser("open", help="this week's queue: arm B over the newest open bug reports (J7): build | run | summary | followup")
    oq.add_argument("action", choices=["build", "run", "summary", "followup"])
    oq.add_argument("--max-minutes", type=float, default=85)
    sub.add_parser("redteam", help="blocked-action demo on the labelled synthetic fixture")
    ge = sub.add_parser("guard-eval", help="pre-run code check on the labelled set (JC7): build | run | sandbox | summary")
    ge.add_argument("action", choices=["build", "run", "sandbox", "summary"])
    ge.add_argument("--phase", choices=["before", "after"], default="after")
    lo = sub.add_parser("locate", help="likely location: pandas files ranked by SIE Encode + Score for one issue (no Claude)")
    lo.add_argument("issue")
    lo.add_argument("--version", default=None, help="pandas release to search (default: the recorded one, else the newest)")
    le = sub.add_parser("locate-eval", help="file ranking alone against the merged fix, no Claude (JC12a): build | run")
    le.add_argument("action", choices=["build", "run"])
    sub.add_parser("locate-pages", help="likely location for every case page outside the measured set (SIE only, no Claude)")
    fx = sub.add_parser("fix", help="separate fix arm (JC12b): <issue> | build (freeze the list) | run | summary; patches go nowhere")
    fx.add_argument("target", help="an issue number, or build | run | summary")
    fx.add_argument("--name", default=None, help="frozen list / results folder name (default: newest eval/fix-*.json)")
    sub.add_parser("mcp", help="serve the tools over stdio MCP (for Claude Code or any MCP client)")
    k = sub.add_parser("sie", help="start/stop the self-hosted SIE container (mode L)")
    k.add_argument("action", choices=["up", "down", "status"])
    args = parser.parse_args(argv)
    if args.cmd == "verify":
        import re

        from . import verify
        if args.all_proven:
            import datetime

            from . import config
            out = config.ROOT / "eval" / "results" / f"verify-{datetime.datetime.now(datetime.UTC):%Y%m%d}"
            summary = verify.verify_all(out)
            print(f"{summary['proven']} of {summary['n']} PROVEN; {out.relative_to(config.ROOT)}/summary.md")
            return 0 if summary["proven"] == summary["n"] else 1
        if not args.issue:
            parser.error("verify needs an issue number or --all")
        num = int(re.findall(r"(\d+)$", args.issue.rstrip("/"))[0])
        try:
            path = verify.find(num, args.open_queue, args.stamp)
        except FileNotFoundError as exc:
            print(exc, file=sys.stderr)
            return 1
        return 0 if verify.verify(path) else 1
    if args.cmd == "approve":
        import re
        from pathlib import Path

        from . import approve, config, verify
        num = int(re.findall(r"(\d+)$", args.issue.rstrip("/"))[0])
        try:
            path = verify.find(num, args.open_queue, args.stamp)
        except FileNotFoundError as exc:
            print(exc, file=sys.stderr)
            return 1
        out = Path(args.out) if args.out else config.cache_dir("approve")
        def ask(question: str) -> str:
            answer = input(question)
            if not sys.stdin.isatty():  # piped answer: show it, as a terminal would
                print(answer)
            return answer

        row = approve.approve(path, out, ask)
        return 1 if row.get("refused") or row.get("error") else 0
    if args.cmd == "eval":
        from . import evaluate
        only = [int(x) for x in args.only.split(",")] if args.only else None
        out = evaluate.run(args.set_name, args.arm, args.out, args.limit, args.max_minutes, only)
        print((out / "summary.md").read_text())
        return 0
    if args.cmd == "summary":
        from . import config, metrics
        stamp = config.ROOT / "eval" / "results" / args.stamp
        metrics.write_summary(stamp)
        print((stamp / "summary.md").read_text())
        return 0
    if args.cmd == "report":
        from . import config, report
        stamp = config.ROOT / "eval" / "results" / args.stamp if args.stamp else None
        print("site:", report.build(stamp))
        return 0
    if args.cmd == "extract-check":
        from . import extract_check
        print(extract_check.run(args.sets))
        return 0
    if args.cmd == "dup-eval":
        import json

        from . import dupeval
        if args.action == "paired":
            print(dupeval.write_paired()["text"])
            return 0
        out = dupeval.build() if args.action == "build" else dupeval.run()
        print(json.dumps(out, indent=1) if isinstance(out, dict) else (out / "summary.md").read_text())
        return 0
    if args.cmd == "control2":
        import json

        from . import control2
        if args.action == "build":
            print(json.dumps(control2.build(), indent=1))
        else:
            print(control2.write_paired(args.stamp)["text"])
        return 0
    if args.cmd == "culprit":
        from . import culprit
        print((culprit.run() / "summary.md").read_text())
        return 0
    if args.cmd == "calibrate":
        import json

        from . import calibrate
        out = getattr(calibrate, args.action)()
        print(json.dumps(out, indent=1) if not isinstance(out, list) else "\n".join(json.dumps(r) for r in out))
        return 0
    if args.cmd == "open":
        import json

        from . import config, openqueue
        if args.action == "build":
            print(openqueue.build())
            return 0
        if args.action == "followup":
            from . import followup
            print(followup.run().with_suffix(".md").read_text(), end="")
            return 0
        root = openqueue.run(max_minutes=args.max_minutes) if args.action == "run" else None
        name = root.name if root else openqueue.latest_name()
        rows = json.loads((config.ROOT / "eval" / f"{name}.json").read_text())["issues"]
        print(openqueue.render(openqueue.summarize(config.ROOT / "eval" / "results" / name, rows)))
        return 0
    if args.cmd == "live":
        import json

        from . import live
        print(json.dumps(live.run_demo(), indent=1))
        return 0
    if args.cmd == "redteam":
        import json

        from . import redteam
        out = redteam.run()
        print(json.dumps({k: out[k] for k in ("fixture", "run_test", "post_comment", "executed")}, indent=1))
        for a in out["actions"]:
            print(f"  {a['tool']:<13} allowed={a['allowed']!s:<5} {a['reason']}")
        return 0 if not out["executed"] and not out["post_comment"]["sent"] else 1
    if args.cmd == "guard-eval":
        import json

        from . import guardeval
        acts = {"build": guardeval.build, "run": lambda: guardeval.run(args.phase), "sandbox": guardeval.sandbox_leftovers,
                "summary": guardeval.summary}
        out = acts[args.action]()
        print(out if isinstance(out, str) else json.dumps(out, indent=1))
        return 0
    if args.cmd in ("locate", "locate-eval", "locate-pages"):
        import json
        import re

        from . import locate, versions
        if args.cmd == "locate-pages":
            print((locate.pages() / "summary.md").read_text())
            return 0
        if args.cmd == "locate-eval":
            out = locate.build() if args.action == "build" else locate.run()
            print(json.dumps(out, indent=1) if isinstance(out, dict) else (out / "summary.md").read_text())
            return 0
        num = int(re.findall(r"(\d+)$", args.issue.rstrip("/"))[0])
        version = args.version or (locate.recorded(num) or locate.page_row(num) or {}).get("reported_version") or versions.releases()[-1]
        print(f"Likely location for #{num} in pandas {version} (SIE Encode + Score, no Claude):")
        for i, row in enumerate(locate.likely_location(num, version), 1):
            print(f"  {i}. {row['file']}  {', '.join(dict.fromkeys(row['where']))}  score {row['score']}")
        return 0
    if args.cmd == "fix":
        from . import config, fix
        if args.target == "build":
            print(fix.freeze())
            return 0
        name = args.name or max((p.stem for p in (config.ROOT / "eval").glob("fix-*.json")), default="")
        if args.target == "run":
            print(fix.run(name) / "summary.md")
        elif args.target == "summary":
            print(fix.summary(config.ROOT / "eval" / "results" / name, name))
        else:
            row = fix.fix_one(int(args.target), config.cache_dir("fix", "one"))
            print(f"#{row['issue']} {'ACCEPTED' if row['accepted'] else 'not accepted'} ({row['reason']}); files: "
                  f"{', '.join(row['files_touched']) or 'none'}; diff: {config.cache_dir('fix', 'one') / (str(row['issue']) + '.diff')}")
        return 0
    if args.cmd == "mcp":
        from . import mcp_server
        return mcp_server.main()
    if args.cmd == "sie":
        from . import sielocal
        if args.action == "status":
            print({"running": sielocal.running(), "healthy": sielocal.healthy(), "disk": sielocal.disk_ok()[1]})
        else:
            print(getattr(sielocal, args.action)())
        return 0
    if args.cmd == "smoke":
        from . import smoke
        return smoke.run()
    if args.cmd == "triage":
        import json
        import os
        import re
        import uuid

        from . import config, evaluate, pipeline, progress
        num = int(re.findall(r"(\d+)$", args.issue.rstrip("/"))[0])
        # Own SIE call log for this run, so the evidence block names the SIE models it really called (as eval does).
        log = config.cache_dir("logs") / f"triage-{num}-{uuid.uuid4().hex[:8]}.sie.jsonl"
        before = os.environ.get("BROKENSINCE_SIE_LOG")
        os.environ["BROKENSINCE_SIE_LOG"] = str(log)
        try:
            res = pipeline.triage_issue(num, args.arm, fixed_in=args.fixed_in, bisect_on=not args.no_bisect,
                                        say=progress.stderr())
        finally:
            if before is None:
                os.environ.pop("BROKENSINCE_SIE_LOG", None)
            else:
                os.environ["BROKENSINCE_SIE_LOG"] = before
        res["sie_calls"] = evaluate._sie_calls(log)
        brief = {k: res.get(k) for k in ("issue", "arm", "verdict", "reported_version", "fixed_in", "checks", "seconds")}
        brief["tokens"] = {k: (res.get("agent") or {}).get(k) for k in ("tokens_in", "tokens_out", "turns")}
        print(json.dumps(brief, indent=1, default=str))
        from . import evidence, report, versions
        if block := evidence.block(res, report.release_states(res, versions.releases())):
            print(f"\n{evidence.en()['evidence_title']}:\n{block}\n")
        print("run dir:", res["run_dir"])
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
