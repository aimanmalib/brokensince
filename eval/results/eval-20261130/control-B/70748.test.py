import pandas as pd
import pint_pandas  # not available in sandbox


def test_describe_pint():
    s = pd.Series([1.0, 2.0, 3.0], dtype="pint[m]")
    s.describe()
