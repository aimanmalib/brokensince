import pandas as pd
import pytest


def test_to_datetime_invalid_errors_raises_valueerror():
    with pytest.raises(ValueError, match="errors must be one of"):
        pd.to_datetime(["2024-01-01"], errors="bogus")
