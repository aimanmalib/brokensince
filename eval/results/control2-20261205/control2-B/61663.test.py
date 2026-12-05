import pandas as pd


def test_guess_datetime_format_z():
    result = pd.tseries.api.guess_datetime_format('2025-06-15T20:25:00.000000Z')
    assert result == '%Y-%m-%dT%H:%M:%S.%f%z'
