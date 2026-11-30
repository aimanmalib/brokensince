import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pyarrow")


def test_convert_dtypes_pyarrow_keeps_nat_in_original():
    arr = np.array(["2020-01-01", "NaT"], dtype="M8[us]")
    df = pd.DataFrame({"a": arr})
    df.convert_dtypes(dtype_backend="pyarrow")
    assert pd.isna(df["a"].iloc[1])
    assert np.isnat(arr[1])
