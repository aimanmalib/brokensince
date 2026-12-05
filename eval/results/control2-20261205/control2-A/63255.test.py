import pandas as pd

def test_where_na():
    s = pd.Series(['aa'])
    result = s.where(pd.Series([False]), other=pd.NA)
    assert result.iloc[0] is pd.NA
