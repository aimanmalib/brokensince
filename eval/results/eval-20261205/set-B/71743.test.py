import numpy as np
import pandas as pd
import pandas._testing as tm
import pytest

pytest.importorskip("pyarrow")


def test_convert_dtypes_pyarrow_keeps_nat_in_original():
    df = pd.DataFrame({"a": np.array(["2020-01-01", "NaT"], dtype="M8[us]")})
    expected = df.copy(deep=True)
    df.convert_dtypes(dtype_backend="pyarrow")
    tm.assert_frame_equal(df, expected)
    assert df["a"].isna().tolist() == [False, True]
