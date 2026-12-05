import numpy as np
import pandas as pd


def test_np_all_any_bool_pyarrow():
    arr = pd.array([True, False], dtype="bool[pyarrow]")
    assert not np.all(arr)
    assert np.any(arr)
