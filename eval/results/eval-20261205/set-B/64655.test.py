import io
import pandas as pd


def test_thousands_trailing_sep_is_string():
    df = pd.read_csv(io.StringIO("a\n1 ,\n"), sep=";", thousands=",", engine="c")
    assert df["a"].iloc[0] == "1 ,"
