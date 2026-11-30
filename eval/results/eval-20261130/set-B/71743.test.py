import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pyarrow")


def test_astype_arrow_timestamp_keeps_nat():
    arr = np.array(["2020-01-01", "NaT"], dtype="M8[us]")
    df = pd.DataFrame({"a": arr.copy()})
    df.convert_dtypes(dtype_backend="pyarrow")
    assert df["a"].isna().tolist() == [False, True]
    assert pd.isna(df["a"].iloc[1])
