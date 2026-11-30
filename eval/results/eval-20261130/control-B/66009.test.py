import pandas as pd
import numpy as np
import pytest


def test_combine_first_duplicate_index_raises():
    s1 = pd.Series([1.0, np.nan, 3.0], index=[0, 0, 1])
    s2 = pd.Series([10.0, 20.0, 30.0], index=[0, 0, 1])
    with pytest.raises(ValueError, match="duplicate"):
        s1.combine_first(s2)
