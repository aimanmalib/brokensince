import threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

def test_threaded_assert_array_equal():
    rng = np.random.default_rng(0)
    for _ in range(200):
        data = pd.DataFrame(rng.random((16, 6)), columns=list("abcdef")).iloc[:, [1, 2, 3, 4, 5]].astype(float)
        b = threading.Barrier(8)
        def closure():
            b.wait()
            np.testing.assert_array_equal(data, data)
        with ThreadPoolExecutor(max_workers=8) as tpe:
            [f.result() for f in [tpe.submit(closure) for _ in range(8)]]
