import pandas as pd
import pandas._testing as tm


def test_arrow_date32_astype_categorical():
    arr = pd.array(["2017-01-01", "2018-01-01", "2019-01-01"], dtype="date32[day][pyarrow]")
    cats = pd.Index(["2017-01-01", "2018-01-01", "2019-01-01"], dtype="M8[s]")
    dtype = pd.CategoricalDtype(cats, ordered=False)
    result = arr.astype(dtype)
    expected = pd.Categorical(cats, dtype=dtype)
    tm.assert_categorical_equal(result, expected)


def test_arrow_duration_astype_categorical():
    arr = pd.core.arrays.ArrowExtensionArray._from_sequence(["1h", "2h", "3h"])
    cats = pd.Index(["1h", "2h", "3h"], dtype="m8[ns]")
    dtype = pd.CategoricalDtype(cats, ordered=False)
    result = arr.astype(dtype)
    expected = pd.Categorical(cats, dtype=dtype)
    tm.assert_categorical_equal(result, expected)
