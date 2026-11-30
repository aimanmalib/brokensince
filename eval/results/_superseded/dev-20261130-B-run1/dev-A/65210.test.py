import pandas as pd

def test_take_fill_value():
    idx = pd.Index([1, 2, 3])
    result = idx.take([0, -1], allow_fill=True, fill_value=99)
    assert list(result) == [1, 99]
