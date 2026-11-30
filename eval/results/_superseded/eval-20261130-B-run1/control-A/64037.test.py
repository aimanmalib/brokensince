import pandas as pd

def test_it():
    s = pd.Series(['100A', None, '300C'])
    assert all(isinstance(x, str) for x in s)
