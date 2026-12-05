import pandas as pd

def test_pivot_dropna_false_no_cartesian():
    data = {
        'a1': ['A', 'B', 'A', None, 'D', 'B', 'A'],
        'a2': ['G', 'F', 'J', 'J', 'J', 'F', 'G'],
        'a3': ['6602', '7059', '9805', '3080', '8625', '5741', '9685'],
        'a4': ['X', None, 'Y', None, 'Z', 'X', 'Y'],
        'b': ['1', '2', '3', '4', '5', '6', '7'],
        'c1': [0, 2, 5, 9, 8, 3, 7],
    }
    df = pd.DataFrame(data)
    res = pd.pivot_table(df, index=['a1', 'a2', 'a3', 'a4'], columns=['b'], values=['c1'],
                         aggfunc={'c1': 'max'}, dropna=False, margins=False, observed=True)
    assert len(res) <= len(df)
