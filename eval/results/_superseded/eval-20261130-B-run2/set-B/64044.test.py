import pandas as pd


def test_to_timedelta_float_and_int_unit_m():
    result = pd.to_timedelta([0.5, 2], unit="m")
    expected = pd.to_timedelta([pd.Timedelta(seconds=30), pd.Timedelta(minutes=2)])
    assert result.as_unit("ns").asi8.tolist() == expected.as_unit("ns").asi8.tolist()
