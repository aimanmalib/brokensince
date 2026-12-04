import pandas as pd

def test_insert_false_float64():
    idx = pd.Index(pd.array([1., 2., 3., 4]))
    result = idx.insert(1, False)
    expected = pd.Index([1.0, False, 2.0, 3.0, 4.0], dtype=object)
    assert result.dtype == object
    assert result[1] is False or result[1] == False and isinstance(result[1], bool)
