"""`brokensince verify <issue>`: re-run one committed result yourself. Docker + PyPI only: no SIE key, no Claude call.

The committed test (`eval/results/<stamp>/<set>-B/<issue>.test.py`) runs in the same sandbox as the harness (sandbox.py) on every
release the result claims something about:
- the reported release must fail with the recorded exception (the harness proof rule, pipeline._verify);
- the fixing release, when known, must pass;
- the adjacent pair, when the run dated the regression, must pass on the last good release and fail on the first broken one;
- when the bug predates the tested range, the oldest tested release must fail too.
PROVEN (rc 0) only when every line matches and the test file is byte-identical to the one the run recorded; otherwise NOT PROVEN
(rc 1). A test edited so that it no longer fails is NOT PROVEN twice: by its sha256 and by the run on the reported release.

The runner is injected (runner(source, version, extras) -> sandbox result) so the unit tests use a fake one.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from pathlib import Path

from packaging.version import Version

from . import config, guard, openqueue, report, sandbox

Runner = Callable[[str, str, list[str]], dict]
_PYARROW = re.compile(r"pyarrow|ArrowDtype|\[pyarrow\]")


def _text() -> dict:
    return json.loads((config.ROOT / "locales" / "en.json").read_text())


def find(issue: int, open_queue: bool = False, stamp: str | None = None) -> Path:
    """The committed result json for this issue: arm B of the published run (or of this week's open queue)."""
    results = config.ROOT / "eval" / "results"
    if open_queue:
        name = stamp or openqueue.latest_name()
        folders = [results / name / "open-B"] if name else []
    else:
        root = results / stamp if stamp else report.latest_stamp()
        folders = sorted(p for p in root.iterdir() if p.is_dir() and p.name.endswith("-B"))
    for folder in folders:
        if (folder / f"{issue}.json").exists():
            return folder / f"{issue}.json"
    raise FileNotFoundError(_text()["vf_missing"].format(issue=issue, where=", ".join(str(f.relative_to(config.ROOT))
                                                                                   for f in folders) or "eval/results"))


def expectations(result: dict) -> list[tuple[str, list[str], str]]:
    """(version, roles, expect) for every release the result makes a claim about. expect = 'fail' | 'pass'."""
    checks = result.get("checks") or {}
    claims: list[tuple[str | None, str, str]] = [((checks.get("reported") or {}).get("version"), "reported", "fail"),
                                                 ((checks.get("fixed") or {}).get("version"), "fixed", "pass")]
    b = checks.get("bisect") or {}
    if b.get("verdict") == "broken_since":
        claims += [(b.get("last_good"), "last_good", "pass"), (b.get("first_broken"), "first_broken", "fail")]
    elif b.get("verdict") == "broken_before_range":
        claims.append((b.get("oldest_tested"), "oldest", "fail"))
    out: dict[str, tuple[list[str], str]] = {}
    for version, role, expect in claims:
        if not version:
            continue
        roles, have = out.setdefault(version, ([], expect))
        if have != expect:
            raise ValueError(f"result claims both pass and fail on {version}")
        roles.append(role)
    return [(v, roles, exp) for v, (roles, exp) in sorted(out.items(), key=lambda kv: Version(kv[0]))]


def _default_runner(source: str, version: str, extras: list[str]) -> dict:
    return sandbox.run_test(source, version, extras)


def verify(result_path: Path, runner: Runner | None = None, say: Callable[[str], None] = print) -> bool:
    """Print one line per release and the verdict. True = PROVEN."""
    runner = runner or _default_runner
    t = _text()
    result = json.loads(result_path.read_text())
    test_path = result_path.with_name(f"{result['issue']}.test.py")
    say(f"#{result['issue']}  {result.get('title', '')}")
    recorded = result.get("test_code") or ""
    if not (result.get("checks") or {}).get("proof") or not recorded:
        say(t["vf_no_proof"].format(verdict=result.get("verdict")))
        return False
    source = test_path.read_text() if test_path.exists() else ""
    rel = test_path.relative_to(config.ROOT) if test_path.is_relative_to(config.ROOT) else test_path
    want, got = hashlib.sha256(recorded.encode()).hexdigest(), hashlib.sha256(source.encode()).hexdigest()
    same = want == got
    say(t["vf_test_same" if same else "vf_test_changed"].format(path=rel, got=got[:12], want=want[:12]))
    if not guard.check(source, use_sie=False, threshold=1.0)["allowed"]:
        say(t["vf_blocked"])
        return False
    exc = (result["checks"].get("reported") or {}).get("exc_type")
    extras = ["pyarrow"] if _PYARROW.search(source) else []
    say(t["vf_env_local" if sandbox.local_mode() else "vf_env"].format(extras=" + pyarrow" if extras else ""))
    ok_all = same
    for version, roles, expect in expectations(result):
        r = runner(source, version, extras)
        status, rexc = r.get("status"), r.get("exc_type")
        if status == "gagal":
            got_word = t["vf_fail"] + (f" ({rexc})" if rexc else "")
            ok = expect == "fail" and rexc == exc
        elif status == "lulus":
            got_word, ok = t["vf_pass"], expect == "pass"
        else:
            got_word, ok = t["vf_other"].format(status=status, exc=rexc or r.get("message", "")), False
        exp_word = t["vf_fail"] + (f" ({exc})" if exc else "") if expect == "fail" else t["vf_pass"]
        say(f"  {version:<8} {' · '.join(t['vf_role_' + x] for x in roles):<24} {t['vf_expect']} {exp_word:<22} {t['vf_got']} {got_word:<22} "
            f"{t['vf_ok'] if ok else t['vf_mismatch']}")
        ok_all = ok_all and ok
    say(t["vf_proven" if ok_all else "vf_not_proven"])
    return ok_all


def proven_results(stamp: str | None = None, open_name: str | None = None) -> list[Path]:
    """Every arm B result the harness proved: the published run's sets, then this week's open queue."""
    results = config.ROOT / "eval" / "results"
    root = results / stamp if stamp else report.latest_stamp()
    folders = sorted(p for p in root.iterdir() if p.is_dir() and p.name.endswith("-B"))
    if name := open_name or openqueue.latest_name():
        folders.append(results / name / "open-B")
    paths = []
    for folder in folders:
        for p in sorted(folder.glob("*.json")):
            if (json.loads(p.read_text()).get("checks") or {}).get("proof"):
                paths.append(p)
    return paths


def verify_all(out: Path, runner: Runner | None = None, say: Callable[[str], None] = print) -> dict:
    """Re-run every proven result; write results.json + summary.md into out. A mismatch is recorded, never dropped."""
    rows = []
    for p in proven_results():
        lines: list[str] = []
        ok = verify(p, runner, lines.append)
        rows.append({"issue": json.loads(p.read_text())["issue"], "set": p.parent.name,
                     "result": str(p.relative_to(config.ROOT)), "proven": ok, "lines": lines})
        say(f"{rows[-1]['set']:<10} #{rows[-1]['issue']:<6} {'PROVEN' if ok else 'NOT PROVEN'}")
    out.mkdir(parents=True, exist_ok=True)
    summary = {"n": len(rows), "proven": sum(r["proven"] for r in rows), "issues": rows}
    (out / "results.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    write_summary(out)
    return summary


def write_summary(out: Path) -> Path:
    """summary.md from results.json (so the text can change without re-running the sandbox)."""
    summary = json.loads((out / "results.json").read_text())
    rows = summary["issues"]
    by_set: dict[str, list[dict]] = {}
    for r in rows:
        by_set.setdefault(r["set"], []).append(r)
    md = ["# `brokensince verify --all`", "",
          "Every arm B result the harness proved, re-run from the committed test with docker + PyPI only (no SIE key, no Claude call).",
          "`PROVEN` = the test file is byte-identical to the recorded one and every claimed release behaves as recorded.", "",
          f"**{summary['proven']} of {summary['n']} `PROVEN`.**", "", "| set | proven | re-run `PROVEN` |", "|---|---|---|"]
    md += [f"| {s} | {len(rs)} | {sum(r['proven'] for r in rs)} |" for s, rs in by_set.items()]
    if bad := [r for r in rows if not r["proven"]]:
        md += ["", "## Not proven on re-run", ""]
        for r in bad:
            md += [f"### #{r['issue']} ({r['set']})", "", "```text", *r["lines"], "```", ""]
    (out / "summary.md").write_text("\n".join(md).rstrip() + "\n")
    return out / "summary.md"
