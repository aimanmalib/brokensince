import pandas as pd
import pytest


def test_where_no_upcast():
    ser = pd.Series([1, 2, 3])
    with pytest.raises(TypeError, match="Invalid value"):
        ser.where([False, True, True], "foo")


def test_mask_no_upcast():
    ser = pd.Series([1, 2, 3])
    with pytest.raises(TypeError, match="Invalid value"):
        ser.mask([True, False, False], 1.5)
