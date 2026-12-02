import pandas as pd
import pandas._testing as tm

def test_eval_inplace_alias():
    df = pd.DataFrame({"old": [1, 2, 3]})
    df.eval("new = old", inplace=True)
    expected = df.copy()
    alias = df["old"]
    alias.iloc[0] = 100
    tm.assert_frame_equal(df, expected)
