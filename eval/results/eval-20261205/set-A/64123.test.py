import pandas as pd
import pytest

@pytest.mark.parametrize("t", ["ga", "Áa", "永a", "🐍a"])
def test_find(t):
    strs = pd.Series([t], dtype=str)
    assert strs.str.find("a")[0] == t.find("a")
