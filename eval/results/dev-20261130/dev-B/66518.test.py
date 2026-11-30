import pandas as pd

def test_right_dtype_matches_subtype():
    arr = pd.arrays.IntervalArray([pd.Interval(0, 2**64)])
    assert arr.right.dtype == arr.dtype.subtype
