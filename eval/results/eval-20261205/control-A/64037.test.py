import pandas as pd

def test_it():
    s = pd.Series([1, None, 3], dtype="Int64")
    assert [type(x) for x in s][1] is type(pd.NA)
    t = pd.Series(['100A', None, '300C'])
    assert str(t.dtype) == "str"
    assert [type(x) for x in t][1] is float
