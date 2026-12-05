import io
import numpy as np
import pandas as pd


def test_large_loc_selection():
    rng = np.random.default_rng(0)
    n = 3000000
    df = pd.DataFrame({"timestamp": rng.random(n) * 1000, "theta": rng.random(n) * 666})
    test_df = pd.read_csv(io.StringIO(df.to_csv()))
    ts = test_df["timestamp"].to_numpy()
    cur = 0.0
    for _ in range(50):
        end = cur + 10.0
        sel = test_df.loc[(test_df["timestamp"] > cur) & (test_df["timestamp"] < end), "theta"]
        expected = int(((ts > cur) & (ts < end)).sum())
        assert sel.shape[0] == expected
        cur = end + 1.0
