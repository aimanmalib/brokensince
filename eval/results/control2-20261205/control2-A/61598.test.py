import pandas as pd
import pandas._testing as tm

def test_invert_consistent():
    df = pd.DataFrame({'A': [1, 9, 6, 2, 7], 'B': [6, 1, 3, 6, 3], 'C': [2, 8, 4, 4, 4]}, index=list('abcde'))
    f = lambda x: ~((x['B'] > 3) & (x['C'] < 8))
    before = df.apply(f, axis=1)
    df['vals'] = before
    after = df.apply(f, axis=1)
    tm.assert_series_equal(before, after)
