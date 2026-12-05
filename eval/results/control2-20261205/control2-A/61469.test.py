import pandas as pd

def test_rows():
    df = pd.DataFrame({
        'a': ['A', 'B', 'A'],
        'b': ['G', 'F', 'J'],
        'c': ['1', '2', '1'],
        'v': [1, 2, 3],
    })
    res = pd.pivot_table(df, index=['a', 'b'], columns=['c'], values='v',
                         aggfunc='max', dropna=False, margins=False, observed=True)
    assert len(res) == 3
