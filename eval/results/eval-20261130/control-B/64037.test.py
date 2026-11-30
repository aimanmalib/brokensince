import pandas as pd

def test_iter():
    s = pd.Series(['100A', None, '300C'])
    assert all(isinstance(x, str) for x in s)
