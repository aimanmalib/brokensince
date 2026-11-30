import numpy as np
import pandas as pd
from pandas.core.algorithms import safe_sort

def test_safe_sort():
    result = safe_sort(np.array(["c", "a", "b"]))
    assert list(result) == ["a", "b", "c"]
    idx = pd.MultiIndex.from_product([["foo1", "bar4"], [2000, 2010]], names=["t", "y"])
    assert len(idx) == 4
