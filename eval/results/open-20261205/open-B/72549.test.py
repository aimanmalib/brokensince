import io
import pandas as pd
import pandas._testing as tm


def test_read_stata_columns_tuple():
    buf = io.BytesIO()
    pd.DataFrame({"a": [1], "b": [2], "c": [3]}).to_stata(buf, write_index=False)
    buf.seek(0)
    result = pd.read_stata(buf, columns=("a", "b"))
    expected = pd.DataFrame({"a": [1], "b": [2]})
    tm.assert_frame_equal(result, expected, check_dtype=False)
