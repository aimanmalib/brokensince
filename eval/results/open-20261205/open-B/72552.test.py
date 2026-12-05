import warnings
import numpy as np
import pandas as pd


def test_empty_complex_mean_no_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error", np.exceptions.ComplexWarning)
        pd.Series([], dtype="complex128").mean()
