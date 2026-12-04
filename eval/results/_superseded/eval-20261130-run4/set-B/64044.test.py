import pandas as pd


def test_to_timedelta_minutes_mixed_float_int():
    result = pd.to_timedelta([0.5, 2], unit="m")
    assert result[0] == pd.Timedelta(seconds=30)
    assert result[1] == pd.Timedelta(minutes=2)
