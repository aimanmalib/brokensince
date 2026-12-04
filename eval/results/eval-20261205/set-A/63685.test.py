import threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

def test_threaded_read():
    data = pd.DataFrame(np.arange(12.0).reshape(4, 3))
    b = threading.Barrier(4)
    def closure():
        b.wait()
        np.testing.assert_array_equal(data, data)
    with ThreadPoolExecutor(max_workers=4) as tpe:
        for f in [tpe.submit(closure) for _ in range(4)]:
            f.result()
