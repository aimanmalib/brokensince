import pandas as pd

def test_eval_inplace_new_col_not_shared():
    df = pd.DataFrame({"old": [1.0, 2.0, 3.0]})
    alias = df["old"]
    df.eval("new = old", inplace=True)
    alias.iloc[0] = 100.0
    assert df["new"].iloc[0] == 1.0
    assert df["old"].iloc[0] == 1.0
