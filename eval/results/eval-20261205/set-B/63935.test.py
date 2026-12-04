import numpy as np
import pandas as pd


def test_permutation_series_string():
    s = pd.Series(["foo", "bar", "baz"])
    rng = np.random.default_rng(0)
    res = rng.permutation(s)
    assert sorted(res) == ["bar", "baz", "foo"]
