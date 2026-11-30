import pandas as pd


def add_two(x):
    if pd.isna(x):
        return pd.NA
    return x + 2


def test_apply_preserves_int64_precision():
    df1 = pd.DataFrame([10000000000000001, None], dtype="Int64")
    df1[0] = df1[0].apply(add_two).astype("Int64")
    assert int(df1[0][0]) == 10000000000000003
