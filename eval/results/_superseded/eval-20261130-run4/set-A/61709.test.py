import pandas as pd

def test_insert_false_float64():
    idx = pd.Index(pd.array([1., 2., 3., 4]))
    result = idx.insert(1, False)
    assert result.dtype == object
    assert result[1] is False or result[1] == False and type(result[1]) is bool
