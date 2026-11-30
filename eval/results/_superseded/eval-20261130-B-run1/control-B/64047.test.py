import pandas as pd


def test_reindex_columns_fill_value_string():
    df = pd.DataFrame(data=["HELLO"], index=range(1, 10), columns=["c"], dtype="string")
    result = df.reindex(columns=["a", "b", "c"], fill_value="test")
    assert list(result.columns) == ["a", "b", "c"]
    assert (result["a"] == "test").all()
