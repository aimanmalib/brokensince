import io
import pandas as pd


def test_thousands_trailing_space_comma_is_string():
    txt = "a\n1 ,\n"
    c = pd.read_csv(io.StringIO(txt), sep=";", thousands=",", engine="c")
    py = pd.read_csv(io.StringIO(txt), sep=";", thousands=",", engine="python")
    assert c["a"].tolist() == py["a"].tolist() == ["1 ,"]
