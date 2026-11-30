import numpy as np
import pandas as pd

def test_shuffle():
    s = pd.Series(["foo", "bar", "baz"])
    rng = np.random.default_rng()
    rng.permutation(s)
