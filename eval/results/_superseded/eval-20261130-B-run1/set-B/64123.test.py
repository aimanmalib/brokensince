import pandas as pd
import pytest

@pytest.mark.parametrize("t", ["ga", "Áa", "永a", "🐍a"])
def test_find_dtype(t):
    pytest.importorskip("pyarrow")
    strs = pd.Series([t], dtype=pd.StringDtype("pyarrow"))
    assert strs.str.find("a")[0] == t.find("a")
