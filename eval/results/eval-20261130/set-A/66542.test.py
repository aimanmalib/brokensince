import pytest
import pandas as pd


def test_to_datetime_invalid_errors():
    with pytest.raises(ValueError, match="errors must be one of"):
        pd.to_datetime(["2024-01-01"], errors="bogus")
