import pandas as pd

def test_eval_inplace_cow():
    df = pd.DataFrame({"old": [1, 2, 3]})
    df.eval("new = old", inplace=True)
    df.iloc[0, df.columns.get_loc("new")] = 100
    assert df["old"].tolist() == [1, 2, 3]
