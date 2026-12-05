import os
import pandas as pd

def test_read_zero_exhausted():
    path = os.path.join(os.path.dirname(pd.__file__), "tests", "io", "sas", "data", "test7.sas7bdat")
    with pd.read_sas(path, encoding="latin-1", iterator=True) as reader:
        reader.read()
        reader.read(1)
        res = reader.read(0)
    assert len(res) == 0
