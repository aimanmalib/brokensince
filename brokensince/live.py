"""Demo case 3 (PRD §10): open pandas issues labelled Bug, opened ≤ 30 days before the run, with self-contained code.
Order = GitHub search order (newest first), not a hand pick; the demo tries the first MAX_TRIES in that order and falls back
to the best "uncertain" control case if none reproduces."""

from __future__ import annotations

import datetime as dt
import json

from . import config, dataset, issues, record

MAX_TRIES = 5


def candidates(days: int = 30, today: dt.date | None = None) -> list[dict]:
    today = today or dt.date.today()
    since = (today - dt.timedelta(days=days)).isoformat()
    repo = config.load()["target"]["repo"]
    rows = []
    for raw in issues.search(f"repo:{repo} is:issue is:open label:Bug created:>={since}", limit=100):
        pub = issues.public_view(raw)
        rec = record.regex_record(pub["body"])
        if not rec.snippets:
            continue
        if any(lbl in pub["labels"] for lbl in ("Needs Info", "Closing Candidate", "Usage Question")):
            continue
        why = dataset.exclusion("\n".join(rec.snippets), pub["labels"])
        if why is None:
            rows.append({"number": pub["number"], "title": pub["title"], "created_at": pub["created_at"],
                         "labels": pub["labels"], "reported_version": rec.value("reported_version")})
    return rows


def write(path=None) -> list[dict]:
    rows = candidates()
    path = path or config.ROOT / "eval" / "live-candidates.json"
    path.write_text(json.dumps({"built": dt.date.today().isoformat(), "rule": "open, label Bug, created <= 30 days, "
                                "self-contained code (dataset.exclusion), not Needs Info/Closing Candidate/Usage Question; "
                                f"demo tries the first {MAX_TRIES} in this order", "issues": rows}, indent=1))
    return rows
