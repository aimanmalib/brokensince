import pandas as pd

def test_insert_bool_into_float64_index():
    idx = pd.Index(pd.array([1., 2., 3., 4]))
    result = idx.insert(1, False)
    assert result.dtype == object
    assert result[1] is False or (result[1] == False and isinstance(result[1], bool))
