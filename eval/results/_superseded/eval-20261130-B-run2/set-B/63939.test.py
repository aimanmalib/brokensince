import pandas as pd
import pandas._testing as tm


def test_unary_neg():
    df = pd.DataFrame({"A": [1, 2, 3]})
    result = df.assign(B=-pd.col("A"))
    expected = df.copy()
    expected["B"] = -df["A"]
    tm.assert_frame_equal(result, expected)
