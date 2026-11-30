import pandas as pd

def test_eval_inplace_alias():
    df = pd.DataFrame({"old": [1, 2, 3]})
    alias = df["old"]
    df.eval("new = old", inplace=True)
    expected = df.copy()
    alias.iloc[0] = 100
    pd.testing.assert_frame_equal(df, expected)
