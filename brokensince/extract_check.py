"""SIE Extract only, over a frozen set: did the whole text work, did splitting rescue it, how many fields came from SIE (D18).

No sandbox, no frontier model: one Extract pass (schema + entity labels) per issue, the same `triage.sie_record` the pipeline uses.
Writes eval/results/extract-<set>-<date>/results.json + summary.md.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone

from . import config, issues, sie, triage

SETS = {"dev": "dev.json", "set": "set.json", "control": "control.json"}


def check(set_names: list[str]) -> dict:
    rows = []
    for name in set_names:
        for item in json.loads((config.ROOT / "eval" / SETS[name]).read_text()):
            pub = issues.fetch(item["number"])
            rec, meta = triage.sie_record(pub["title"], pub.get("body") or "")
            schema = (meta["chars_used"] or {}).get("schema") or {}
            rows.append({"set": name, "issue": item["number"], "chars": meta["chars_total"],
                         "whole_text_ok": schema.get("items") == 1, "items": schema.get("items", 0),
                         "items_ok": schema.get("items_ok", 1 if schema.get("items") == 1 else 0),
                         "extract_ok": meta["error"] is None and bool(schema),
                         "sie_fields": sorted(k for k, v in rec.to_dict().items() if isinstance(v, dict) and v.get("source") == "sie"),
                         "error": meta["error"], "usage": meta["usage"]})
    return {"sets": set_names, "model": sie.models()["extract"], "mode": sie.mode(),
            "chunk_chars": config.load()["sie"]["extract_chunk_chars"], "max_chunks": config.load()["sie"]["extract_max_chunks"],
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": rows}


def summary(res: dict) -> str:
    rows = res["rows"]
    lines = [f"# SIE Extract check: {', '.join(res['sets'])} ({res['at']})", "",
             f"Model `{res['model']}`, mode {res['mode']}; items of at most {res['chunk_chars']} characters, "
             f"at most {res['max_chunks']} per pass. Code: `brokensince/triage.py` (`_extract`, `split_items`).", "",
             "| set | issues | whole text accepted | Extract worked after splitting | no Extract at all | fields from SIE |",
             "|---|---|---|---|---|---|"]
    for name in res["sets"] + ["all"]:
        part = rows if name == "all" else [r for r in rows if r["set"] == name]
        if not part:
            continue
        whole = sum(r["whole_text_ok"] for r in part)
        ok = sum(r["extract_ok"] for r in part)
        lines.append(f"| {name} | {len(part)} | {whole} | {ok - whole} | {len(part) - ok} | {sum(len(r['sie_fields']) for r in part)} |")
    credits = sum(int((r.get("usage") or {}).get("credits_charged") or 0) for r in rows)
    lines += ["", f"Before this change an issue whose whole text was rejected had no Extract (the column «whole text accepted» "
              f"is what the old code got). SIE credits charged in this check: {credits}.", ""]
    return "\n".join(lines)


def run(set_names: list[str]) -> str:
    t0 = time.monotonic()
    res = check(set_names)
    res["seconds"] = round(time.monotonic() - t0, 1)
    out = config.ROOT / "eval" / "results" / f"extract-{'-'.join(set_names)}-{res['at'][:10].replace('-', '')}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    text = summary(res)
    (out / "summary.md").write_text(text)
    return text
