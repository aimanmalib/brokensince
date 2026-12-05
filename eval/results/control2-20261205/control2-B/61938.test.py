import numpy as np
import pandas as pd


def test_object_metadata_preserved():
    arr = np.array(["a"], dtype=np.dtype("O", metadata={"foo": "bar"}))
    assert pd.Series(arr).to_numpy().dtype.metadata is not None
