import pandas as pd
import pandas._testing as tm


def test_eval_duplicated_columns_consistent():
    df = pd.DataFrame(
        {'a': range(3), 'b': range(10, 13), 'c': range(3)}
    ).rename(columns={'b': 'a'})
    result = df.eval('a == 1')
    expected = pd.eval('a == 1', resolvers=(df,))
    tm.assert_equal(result, expected)
