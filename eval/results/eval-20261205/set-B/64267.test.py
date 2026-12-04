import pandas as pd
import pandas._testing as tm


def test_col_pow():
    df = pd.DataFrame({"height": [170, 180], "weight": [70, 80]})
    result = df.assign(b=(pd.col("height") / 100) ** 2)
    expected = df.assign(b=(df["height"] / 100) ** 2)
    tm.assert_frame_equal(result, expected)
