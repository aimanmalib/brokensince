import pandas as pd
import pandas._testing as tm


def test_rename_keeps_nullable_index_dtype():
    df = pd.DataFrame(
        {"val": [1, 2, 3]},
        index=pd.Index(pd.array([1, 2, 3], dtype="Int64"), name="id"),
    )
    result = df.rename({1: 9})
    expected = pd.DataFrame(
        {"val": [1, 2, 3]},
        index=pd.Index(pd.array([9, 2, 3], dtype="Int64"), name="id"),
    )
    tm.assert_frame_equal(result, expected)
