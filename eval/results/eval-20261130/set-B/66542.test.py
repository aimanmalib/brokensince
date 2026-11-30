import pandas as pd


def test_to_datetime_invalid_errors():
    # should raise a clear ValueError ("errors must be one of 'raise', or 'coerce'.")
    pd.to_datetime(["2024-01-01"], errors="bogus")
