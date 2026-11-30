import io
import pandas as pd


def test_thousands_trailing_sep_is_string():
    res = pd.read_csv(io.StringIO("a\n1 ,\n"), sep=";", thousands=",", engine="c")
    assert res["a"].iloc[0] == "1 ,"
