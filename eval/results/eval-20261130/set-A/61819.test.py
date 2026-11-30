import pandas as pd

def test_legacy_copy_keeps_name():
    s = pd.Series(['a'], name='hi')
    state = dict(s.__getstate__())
    state.pop('_name', None)
    state['name'] = 'hi'
    state['_metadata'] = ['name']
    ser = pd.Series.__new__(pd.Series)
    ser.__setstate__(state)
    assert ser.name == 'hi'
    assert ser.copy().name == 'hi'
