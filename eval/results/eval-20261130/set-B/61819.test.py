import pandas as pd

def test_legacy_state_copy_keeps_name():
    ser = pd.Series(['a'], name='hi')
    state = dict(ser.__getstate__())
    state.pop('_name', None)
    state['name'] = 'hi'
    state['_metadata'] = ['name']
    new = pd.Series.__new__(pd.Series)
    new.__setstate__(state)
    assert new.name == 'hi'
    assert new.copy().name == 'hi'
