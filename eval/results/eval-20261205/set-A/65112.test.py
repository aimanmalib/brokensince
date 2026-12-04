import pandas as pd
import pandas._testing as tm


def test_str_getitem_arrow_backend():
    x = pd.Series(["abc"])
    conv = x.convert_dtypes(dtype_backend="pyarrow")
    result = conv.str[0]
    assert result.astype(object).tolist() == ["a"]
