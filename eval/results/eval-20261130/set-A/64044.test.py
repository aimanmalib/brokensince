import pandas as pd


def test_to_timedelta_mixed_float_int_unit_minutes():
    result = pd.to_timedelta([0.5, 2], unit="m")
    expected = pd.to_timedelta(["0 days 00:00:30", "0 days 00:02:00"])
    assert (result.as_unit("ns") == expected.as_unit("ns")).all()
