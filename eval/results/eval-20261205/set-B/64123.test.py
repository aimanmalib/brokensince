import pandas as pd
import pytest

@pytest.mark.parametrize("t", ["ga", "Áa", "永a", "🐍a"])
def test_find_chars(t):
    pytest.importorskip("pyarrow")
    result = pd.Series([t], dtype=pd.StringDtype("pyarrow")).str.find("a")[0]
    assert result == t.find("a")
