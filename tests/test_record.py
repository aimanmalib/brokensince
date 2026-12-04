from brokensince import record

BODY = """### Reproducible Example

```python
import pandas as pd
df = pd.DataFrame({"a": [1]})
df.groupby("a").agg("sum")
```

### Issue Description
Raises
```
TypeError: unsupported operand
```

### Installed Versions

<details>

```
INSTALLED VERSIONS
------------------
commit                : 1234
python                : 3.12.4.final.0
OS                    : Linux
pandas                : 3.0.1
numpy                 : 2.3.1
pyarrow               : None
```
</details>
"""


def test_show_versions():
    assert record.show_versions(BODY) == {"pandas": "3.0.1", "python": "3.12.4.final.0", "numpy": "2.3.1", "os": "Linux"}


def test_regex_record():
    rec = record.regex_record(BODY)
    assert rec.value("reported_version") == "3.0.1"
    assert rec.reported_version.source == "regex"
    assert rec.pyarrow_version is None
    assert rec.error_type.value == "TypeError"
    assert len(rec.snippets) == 1 and "groupby" in rec.snippets[0]


def test_loose_version_text():
    rec = record.regex_record("I am on pandas 2.3.1 and this breaks")
    assert rec.value("reported_version") == "2.3.1"
    assert rec.reported_version.confidence < 1.0


TOO_LONG = {"model": "fastino/gliner2-large-v1", "data": {}, "entities": [],
            "error": {"code": "INPUT_TOO_LONG", "message": "GLiNER2 extraction requires the entire text to fit one window."}}


def _long_report() -> tuple[str, str]:
    para = "The result differs from the previous release when the frame has a categorical column. " * 6
    body = "\n\n".join([para, "```python\nimport pandas as pd\npd.Series([1]).sum()\n```", para, para])
    return "BUG: sum on categorical", body


def test_extract_error_in_body_splits_text_and_merges(monkeypatch):
    """INPUT_TOO_LONG comes back as a payload, not an exception (run 4: 17/60 issues had no Extract). Sabotage: drop the
    _failed() check in triage._extract and this test goes red (the whole-text payload is taken as the result)."""
    from brokensince import sie, triage
    monkeypatch.setattr(triage.config, "load", lambda: {"sie": {"extract_chunk_chars": 900, "extract_max_chunks": 4},
                                                         "thresholds": {"field_min_confidence": 0.4}})
    monkeypatch.setattr(sie, "options", lambda: {"extract_labels": False})
    seen = []

    def schema(text, *_a, **_k):
        seen.append(("schema", len(text)))
        if len(text) > 900:
            return TOO_LONG
        n = sum(1 for k in seen if k[0] == "schema") - 1
        return {"model": "fastino/gliner2-large-v1", "request": {"usage": {"input_tokens": 10, "credits_charged": 1}},
                "data": {"expected behavior": "the same sum as 2.2.3"} if n == 1 else {"actual behavior": "a different sum"}}

    def entities(text, _labels):
        seen.append(("labels", len(text)))
        if len(text) > 900:
            return TOO_LONG
        return {"model": "fastino/gliner2-large-v1", "request": {"usage": {"input_tokens": 5}},
                "entities": [{"text": "sum", "label": "pandas function or method", "score": 0.9},
                             {"text": "a different sum", "label": "exception name", "score": 0.8}]}
    monkeypatch.setattr(sie, "extract_schema", schema)
    monkeypatch.setattr(sie, "extract_entities", entities)
    title, body = _long_report()
    rec, meta = triage.sie_record(title, body)
    assert meta["error"] is None
    assert meta["chars_used"]["schema"]["items"] > 1 and all(n <= 900 for k, n in seen[1:] if k == "schema")
    assert rec.expected.source == "sie" and rec.expected.value == "the same sum as 2.2.3"
    assert rec.actual.source == "sie" and rec.actual.value == "a different sum"
    assert "sum" in rec.api_names
    assert meta["usage"]["credits_charged"] == meta["chars_used"]["schema"]["items_ok"]


def test_extract_all_items_fail_keeps_regex_record(monkeypatch):
    from brokensince import sie, triage
    monkeypatch.setattr(triage.config, "load", lambda: {"sie": {"extract_chunk_chars": 900, "extract_max_chunks": 4},
                                                         "thresholds": {"field_min_confidence": 0.4}})
    monkeypatch.setattr(sie, "options", lambda: {"extract_labels": False})
    monkeypatch.setattr(sie, "models", lambda: {"extract": "m"})
    monkeypatch.setattr(sie, "extract_schema", lambda *a, **k: TOO_LONG)
    monkeypatch.setattr(sie, "extract_entities", lambda *a, **k: TOO_LONG)
    rec, meta = triage.sie_record(*_long_report())
    assert "INPUT_TOO_LONG" in meta["error"] and rec.snippets


def test_split_items_respects_size_and_boundaries():
    from brokensince import triage
    text = "\n\n".join(["a" * 500, "```python\nx = 1\n```", "b" * 2000, "c" * 100])
    items = triage.split_items(text, 900, 10)
    assert all(len(i) <= 900 for i in items)
    assert items[0].startswith("a" * 500) and "```python\nx = 1\n```" in items[0]
    assert "".join(items).replace("\n", "") == text.replace("\n", "")
    assert len(triage.split_items(text, 900, 2)) == 2


def test_bare_exception_line_is_not_a_message():
    """#65778: 'AssertionError:' then a closing fence gave error_message '```'."""
    rec = record.regex_record("```\nAssertionError:\n```\n\nThis suggests to_dict ignores into=")
    assert rec.error_type.value == "AssertionError" and rec.error_message is None
    rec = record.regex_record("ValueError: cannot reindex on an axis with duplicate labels")
    assert rec.error_message.value == "cannot reindex on an axis with duplicate labels"


def test_gate_uses_calibrated_threshold_per_mode(monkeypatch):
    from brokensince import record, triage
    monkeypatch.setenv("BROKENSINCE_SIE_MODE", "S")
    rec = record.regex_record("```python\nimport pandas as pd\npd.Series([1])\n```")
    d = {"kind": {"answer": "bug", "probabilities": {"bug": 0.8}},
         "reproducible_here": {"answer": "needs_file", "probabilities": {"self_contained": 0.3, "needs_file": 0.4}}}
    assert triage.gate(d, rec)[0] is True            # 0.3 >= 0.2 (D16)
    d["reproducible_here"]["probabilities"]["self_contained"] = 0.1
    assert triage.gate(d, rec)[0] is False
    d = {"kind": {"answer": "performance", "probabilities": {"performance": 0.5}}, "reproducible_here": {"answer": "self_contained"}}
    assert triage.gate(d, rec)[0] is False           # kind rule kept
