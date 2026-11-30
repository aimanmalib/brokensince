import numpy as np
import pandas as pd
import pandas._testing as tm


def test_convert_dtypes_pyarrow_keeps_nat_in_original():
    arr = np.array(["2020-01-01", "NaT"], dtype="M8[us]")
    df = pd.DataFrame({"a": arr})
    expected = df.copy(deep=True)
    df.convert_dtypes(dtype_backend="pyarrow")
    tm.assert_frame_equal(df, expected)
    assert pd.isna(df.loc[1, "a"])
