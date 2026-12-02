import pandas as pd

def test_insert_false_float64():
    idx = pd.Index(pd.array([1., 2., 3., 4]))
    result = idx.insert(1, False)
    assert result.dtype == object
    assert result[1] is False or (isinstance(result[1], bool) and result[1] == False)
