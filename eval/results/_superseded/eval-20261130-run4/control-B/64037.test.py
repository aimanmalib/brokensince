import pandas as pd

def test_iter():
    s = pd.Series(['100A', None, '300C'])
    assert [type(x) for x in s] == [str, str, str]
