import pandas as pd


class MyDict(dict):
    pass


def test_to_dict_index_into_nested():
    df = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
    out = df.to_dict(orient="index", into=MyDict)
    assert isinstance(out, MyDict)
    assert isinstance(out[0], MyDict)
