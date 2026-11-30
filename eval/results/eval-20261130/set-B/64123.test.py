import pandas as pd
import pytest

@pytest.mark.parametrize("t", ["ga", "Áa", "永a", "🐍a"])
def test_find_dtype(t):
    expected = t.find("a")
    assert pd.Series([t], dtype=object).str.find("a")[0] == expected
    assert pd.Series([t], dtype=str).str.find("a")[0] == expected
