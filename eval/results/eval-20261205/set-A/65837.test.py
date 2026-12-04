import time
import pandas as pd

def test_searchsorted_str_fast():
    vals = ["A" + str(i) for i in range(1, 2000)]
    data = [v for v in vals for _ in range(1000)]
    s = pd.Series(data)
    t = time.perf_counter()
    for _ in range(3):
        s.searchsorted("A1500", "left")
    assert (time.perf_counter() - t) / 3 < 0.05
