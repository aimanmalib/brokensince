import pandas as pd


def test_str_getitem_arrow_extension_array():
    x = pd.Series(["abc"])
    conv = x.convert_dtypes(dtype_backend="pyarrow")
    result = conv.str[0]
    assert result.iloc[0] == "a"
