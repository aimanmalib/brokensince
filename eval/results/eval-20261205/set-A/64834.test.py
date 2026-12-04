import pandas as pd

def test_bdate_range_end_weekend():
    assert len(pd.bdate_range(end='20260321', periods=3)) == 3
    assert len(pd.bdate_range(end='20260322', periods=3)) == 3
