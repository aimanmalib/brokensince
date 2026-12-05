import pandas as pd

def test_it():
    df = pd.DataFrame({'A': [1, 9, 6, 2, 7],'B': [6, 1, 3, 6, 3],'C': [2, 8, 4, 4, 4]}, index=list('abcde'))
    f = lambda x: ~((x['B'] > 3) & (x['C'] < 8))
    first = df.apply(f, axis=1)
    df['vals'] = first
    second = df.apply(f, axis=1)
    assert second.tolist() == first.tolist()
