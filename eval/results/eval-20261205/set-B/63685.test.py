import threading
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
import numpy as np
from pandas import read_csv

CSV = '"Obs","A","B","C"\n' + "\n".join(f"{i},{i*1.5},{i*3},{i*7}" for i in range(16)) + "\n"

def test_threaded_assert_array_equal():
    data = read_csv(StringIO(CSV)).iloc[:, [1, 2, 3]].astype(float)
    for _ in range(200):
        b = threading.Barrier(8)
        def closure():
            b.wait()
            np.testing.assert_array_equal(data, data)
        with ThreadPoolExecutor(max_workers=8) as tpe:
            [f.result() for f in [tpe.submit(closure) for _ in range(8)]]
