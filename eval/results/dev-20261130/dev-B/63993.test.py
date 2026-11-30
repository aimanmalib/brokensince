import pandas as pd
import pandas._testing as tm


def test_reindex_columns_str_fill_value():
    result = pd.DataFrame(data={"a": [0]}).reindex(
        columns=["a", "b", "c"], fill_value="missing"
    )
    expected = pd.DataFrame(
        {"a": [0], "b": ["missing"], "c": ["missing"]}
    )
    tm.assert_frame_equal(result, expected)
