import numpy as np
import pandas as pd


def test_is_signed_integer_dtype_np_floating():
    assert pd.api.types.is_signed_integer_dtype(np.floating) is False
