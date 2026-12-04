import pandas as pd
import pandas._testing as tm


def test_col_pow():
    df = pd.DataFrame({"height": [170, 180], "weight": [70, 80]})
    result = df.assign(b=pd.col("height") ** 2)
    expected = pd.DataFrame(
        {"height": [170, 180], "weight": [70, 80], "b": [28900, 32400]}
    )
    tm.assert_frame_equal(result, expected)
