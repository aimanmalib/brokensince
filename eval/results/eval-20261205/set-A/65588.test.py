import pandas as pd
import pandas._testing as tm


def test_eval_duplicated_columns_consistent():
    df = pd.DataFrame(
        {"a": range(3), "b": range(10, 13), "c": range(3)}
    ).rename(columns={"b": "a"})
    expected = pd.eval("a == 1", resolvers=(df,))
    result = df.eval("a == 1")
    tm.assert_equal(result, expected)
