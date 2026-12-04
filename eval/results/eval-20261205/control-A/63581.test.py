import numpy as np
import pandas as pd


def test_iloc_sparse_and_numpy_column():
    df = pd.DataFrame({
        "id": ["A", "B"],
        "arr": [np.array([1.0, 2.0]), np.array([3.0, 4.0])],
    })
    df["sparse"] = pd.arrays.SparseArray([1, 1], fill_value=0)
    row = df[df["id"] == "A"].iloc[0]
    assert row["id"] == "A"
    assert row["sparse"] == 1
