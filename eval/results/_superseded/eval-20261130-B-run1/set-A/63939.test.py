import pandas as pd
import pandas._testing as tm


def test_unary_neg_col():
    df = pd.DataFrame({"A": [1, 2, 3]})
    result = df.assign(B=-pd.col("A"))
    expected = pd.DataFrame({"A": [1, 2, 3], "B": [-1, -2, -3]})
    tm.assert_frame_equal(result, expected)
