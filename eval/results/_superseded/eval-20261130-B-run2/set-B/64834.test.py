import pandas as pd

def test_bdate_range_end_weekend():
    for end in ["20260320", "20260321", "20260322"]:
        r = pd.bdate_range(end=end, periods=3)
        assert len(r) == 3
        assert list(r.strftime("%Y-%m-%d")) == ["2026-03-18", "2026-03-19", "2026-03-20"]
