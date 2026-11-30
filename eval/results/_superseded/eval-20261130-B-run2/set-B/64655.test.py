import io
import pandas as pd
import pandas._testing as tm


def test_thousands_trailing_sep_is_string():
    df = pd.read_csv(io.StringIO("a\n1 ,\n"), sep=";", thousands=",", engine="c")
    expected = pd.DataFrame({"a": ["1 ,"]})
    tm.assert_frame_equal(df, expected)
