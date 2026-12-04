import pandas as pd
import pandas._testing as tm


def test_eval_inplace_cow():
    df = pd.DataFrame({"a": [1, 2, 3]})
    df.eval("b = a", inplace=True)
    orig = df.copy()
    alias_a = df["a"]
    alias_b = df["b"]
    alias_a.iloc[0] = 100
    tm.assert_frame_equal(df, orig)
    alias_b.iloc[1] = 200
    tm.assert_frame_equal(df, orig)
