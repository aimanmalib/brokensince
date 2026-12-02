import threading
from concurrent.futures import ThreadPoolExecutor
from io import StringIO

import numpy as np
from pandas import read_csv

CSV = """Obs,GNPDEFL,GNP,UNEMP,ARMED,POP,YEAR
1,83,234289,2356,1590,107608,1947
2,88.5,259426,2325,1456,108632,1948
3,88.2,258054,3682,1616,109773,1949
"""


def test_threaded_assert_array_equal():
    data = read_csv(StringIO(CSV)).iloc[:, [1, 2, 3, 4, 5, 6]].astype(float)
    b = threading.Barrier(4)

    def closure():
        b.wait()
        np.testing.assert_array_equal(data, data)

    with ThreadPoolExecutor(max_workers=4) as tpe:
        futures = [tpe.submit(closure) for _ in range(4)]
        [f.result() for f in futures]
