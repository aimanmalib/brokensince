import pandas as pd

def test_to_timedelta_float_list_unit():
    result = pd.to_timedelta([1.0, 1.01], unit="s")
    assert result[0] == pd.Timedelta(seconds=1)
    assert result[1] == pd.Timedelta(seconds=1.01)
