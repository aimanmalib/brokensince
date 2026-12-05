import numpy as np
import pandas as pd

def test_select():
    rng = np.random.default_rng(0)
    n = 3000000
    df = pd.DataFrame({"timestamp": rng.random(n) * 1000, "theta": rng.random(n) * 666})
    t = 0.0
    for _ in range(50):
        e = t + 10.0
        s = df.loc[(df["timestamp"] > t) & (df["timestamp"] < e), "theta"]
        assert s.shape[0] > 0
        t = e + 1.0
