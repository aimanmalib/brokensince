import pandas as pd

def test_consistent():
    arr = pd.arrays.IntervalArray([pd.Interval(0, 2**64)])
    assert arr.dtype.subtype == arr.left.dtype == arr.right.dtype
