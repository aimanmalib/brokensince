import pandas as pd

def test_df_from_index_independent():
    idx = pd.Index([1, 2, 3, 4], dtype="Int64")
    df = pd.DataFrame(idx)
    df.iloc[0, 0] = 100
    assert list(idx) == [1, 2, 3, 4]
