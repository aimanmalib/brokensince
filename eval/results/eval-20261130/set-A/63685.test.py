import threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

def test_race():
    n = 8
    for _ in range(200):
        data = pd.DataFrame(np.random.rand(16, 6), columns=list("abcdef"))
        b = threading.Barrier(n)
        def closure():
            b.wait()
            np.testing.assert_array_equal(data, data)
        with ThreadPoolExecutor(max_workers=n) as tpe:
            fs = [tpe.submit(closure) for _ in range(n)]
            [f.result() for f in fs]
