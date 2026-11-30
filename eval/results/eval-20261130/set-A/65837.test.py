import time
import pandas as pd

def test_searchsorted_str_fast():
    vals = ["A%07d" % i for i in range(2000) for _ in range(1000)]
    s = pd.Series(vals)
    s.searchsorted("A0000100", "left")
    t = time.perf_counter()
    for _ in range(5):
        res = s.searchsorted("A0000100", "left")
    el = (time.perf_counter() - t) / 5
    assert res == 100000
    assert el < 0.005, el
