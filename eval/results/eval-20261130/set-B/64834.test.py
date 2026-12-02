import pandas as pd

def test_bdate_range_end_weekend():
    r = pd.bdate_range(end='20260321', periods=3)
    assert len(r) == 3
    assert list(r.strftime('%Y-%m-%d')) == ['2026-03-18', '2026-03-19', '2026-03-20']

def test_bdate_range_end_sunday():
    assert len(pd.bdate_range(end='20260322', periods=3)) == 3
