import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pyarrow")


def test_convert_dtypes_pyarrow_keeps_nat_in_original():
    df = pd.DataFrame({"a": np.array(["2020-01-01", "NaT"], dtype="M8[us]")})
    df.convert_dtypes(dtype_backend="pyarrow")
    assert df["a"].isna().tolist() == [False, True]
