import pandas as pd

def test_idx_not_mutated():
    idx = pd.Index([1, 2, 3])
    df = pd.DataFrame(idx)
    df.iloc[0] = 99
    assert list(idx) == [1, 2, 3]
