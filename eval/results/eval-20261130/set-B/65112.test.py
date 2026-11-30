import pandas as pd
import pandas._testing as tm


def test_str_getitem_arrow_extension_array():
    x = pd.Series(["abc"]).convert_dtypes(dtype_backend="pyarrow")
    result = x.str[0]
    assert result.iloc[0] == "a"
