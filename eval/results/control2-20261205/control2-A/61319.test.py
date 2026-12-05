import pandas as pd

def test_filter_like():
    df = pd.DataFrame({"avg_diff": [1], "med_diff": [2], "Mixed": [3]})
    assert list(df.filter(like="diff").columns) == ["avg_diff", "med_diff"]
