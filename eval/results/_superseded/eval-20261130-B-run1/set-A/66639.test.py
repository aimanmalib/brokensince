import io
import pandas as pd


def test_sep_none_falls_back():
    df = pd.read_csv(io.StringIO("a;b\n1;2\n"), sep=None)
    assert list(df.columns) == ["a", "b"]
