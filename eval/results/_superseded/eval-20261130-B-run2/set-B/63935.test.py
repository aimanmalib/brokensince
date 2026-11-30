import pandas as pd
import numpy as np

def test_shuffle():
    s = pd.Series(["foo", "bar", "baz"])
    rng = np.random.default_rng()
    rng.permutation(s)
