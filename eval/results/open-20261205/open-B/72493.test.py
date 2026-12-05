import io
import numpy as np
import pandas as pd
import pytest


@pytest.mark.parametrize(
    "ser",
    [
        pd.Series(pd.array(["a", "b", "c"], dtype=pd.StringDtype("python"))),
        pd.Series(pd.arrays.SparseArray(np.array(["a", "b", "c"], dtype=object), fill_value="a")),
    ],
)
def test_info_memory_qualifier(ser):
    buf = io.StringIO()
    ser.to_frame("a").info(buf=buf)
    line = [ln for ln in buf.getvalue().splitlines() if "memory usage" in ln][0]
    assert "+" in line
