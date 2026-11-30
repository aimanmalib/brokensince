import pandas as pd


def test_astype_categorical_date32():
    arr = pd.array(["2017-01-01", "2018-01-01", "2019-01-01"], dtype="date32[day][pyarrow]")
    cats = pd.Index(["2017-01-01", "2018-01-01", "2019-01-01"], dtype="M8[s]")
    dtype = pd.CategoricalDtype(cats, ordered=False)
    result = arr.astype(dtype)
    assert not pd.isna(result).any()
    assert list(result.categories) == list(cats)
