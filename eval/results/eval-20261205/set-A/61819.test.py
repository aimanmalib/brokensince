import pandas as pd


def test_legacy_series_copy_keeps_name():
    ser = pd.Series(['a'], name='hi')
    state = dict(ser.__getstate__())
    state['_metadata'] = ['name']
    state['name'] = 'hi'
    legacy = pd.Series.__new__(pd.Series)
    legacy.__setstate__(state)
    pd.testing.assert_series_equal(legacy, ser)
    pd.testing.assert_series_equal(legacy, legacy.copy())
