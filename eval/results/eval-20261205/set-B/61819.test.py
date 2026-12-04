import pandas as pd

def test_legacy_state_copy_keeps_name():
    s = pd.Series(['a'], name='hi')
    state = dict(s.__getstate__())
    state['_metadata'] = ['name']
    state.pop('_name', None)
    state['name'] = 'hi'
    ser = pd.Series.__new__(pd.Series)
    ser.__setstate__(state)
    assert ser.name == 'hi'
    assert ser.copy().name == 'hi'
