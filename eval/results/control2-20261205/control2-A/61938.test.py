import pandas as pd, numpy as np

def test_meta():
    arr = np.array(["a"], dtype=np.dtype("O", metadata={"foo": "bar"}))
    assert pd.Series(arr).to_numpy().dtype.metadata is not None
