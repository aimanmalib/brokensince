import pandas as pd

def test_reindex_fill_value():
    df = pd.DataFrame(data=["HELLO"], index=range(1, 10)[:1], columns=["c"], dtype="string")
    res = df.reindex(columns=["a", "b", "c"], fill_value="test")
    assert res.loc[1, "a"] == "test"
    assert res.loc[1, "c"] == "HELLO"
