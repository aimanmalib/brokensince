import pandas as pd

def test_unstack_nosort():
    mi = pd.MultiIndex.from_tuples([("A","1"),("A","2"),("B","1"),("B","2"),("C","1"),("C","2"),("A","3"),("B","3"),("C","3")], names=['level_1','level_2'])
    s = pd.Series([f"{a} {b}" for a, b in mi], index=mi, name='Example')
    res = s.groupby(['level_1','level_2'], sort=False).sum().unstack('level_2', sort=False)
    for r in res.index:
        for c in res.columns:
            assert res.loc[r, c] == f"{r} {c}"
