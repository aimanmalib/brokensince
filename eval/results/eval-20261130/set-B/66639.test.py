import io
import pandas as pd
import pandas._testing as tm


def test_read_csv_sep_none_falls_back_to_python():
    with tm.assert_produces_warning(None, check_stacklevel=False, raise_on_extra_warnings=False):
        result = pd.read_csv(io.StringIO("a;b\n1;2\n"), sep=None)
    expected = pd.DataFrame({"a": [1], "b": [2]})
    tm.assert_frame_equal(result, expected)
