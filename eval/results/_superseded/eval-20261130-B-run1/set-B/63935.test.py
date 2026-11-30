import numpy as np
import pandas as pd


def test_shuffle_string_series():
    s = pd.Series(["foo", "bar", "baz"])
    rng = np.random.default_rng(0)
    result = rng.permutation(s)
    assert sorted(result) == ["bar", "baz", "foo"]
