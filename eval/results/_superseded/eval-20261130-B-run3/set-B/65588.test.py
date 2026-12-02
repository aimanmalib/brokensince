import pandas as pd
import pandas._testing as tm


def test_eval_duplicated_columns_consistent():
    df = pd.DataFrame(
        {"a": range(3), "b": range(10, 13), "c": range(3)}
    ).rename(columns={"b": "a"})
    result = df.eval("a == 1")
    expected = pd.eval("a == 1", resolvers=(df,))
    if isinstance(expected, pd.DataFrame):
        tm.assert_frame_equal(result, expected)
    else:
        tm.assert_series_equal(result, expected)
