import datetime as dt

from brokensince import issues, live


def test_live_candidates_filter(monkeypatch):
    body_ok = "```python\nimport pandas as pd\npd.Series([1]).sum()\n```"
    raw = [
        {"number": 1, "html_url": "u", "title": "BUG ok", "body": body_ok, "labels": [{"name": "Bug"}], "created_at": "x"},
        {"number": 2, "html_url": "u", "title": "BUG file", "body": "```python\npd.read_csv('a.csv')\n```",
         "labels": [{"name": "Bug"}], "created_at": "x"},
        {"number": 3, "html_url": "u", "title": "info", "body": body_ok, "labels": [{"name": "Bug"}, {"name": "Needs Info"}],
         "created_at": "x"},
        {"number": 4, "html_url": "u", "title": "no code", "body": "it breaks", "labels": [{"name": "Bug"}], "created_at": "x"},
    ]
    seen = {}
    monkeypatch.setattr(issues, "search", lambda q, limit=100: seen.setdefault("q", q) and raw)
    rows = live.candidates(today=dt.date(2026, 11, 30))
    assert [r["number"] for r in rows] == [1]
    assert "created:>=2026-10-31" in seen["q"] and "is:open" in seen["q"]
