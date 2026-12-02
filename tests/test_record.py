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


def test_shrinking_falls_back_to_shorter_text():
    from brokensince import triage
    seen = []

    def call(t):
        seen.append(len(t))
        if len(t) > 1000:
            raise RuntimeError("server error")
        return {"ok": True}
    res, used = triage._shrinking(call, "x" * 2000)
    assert res == {"ok": True} and used == 1000 and seen == [2000, 1000]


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
