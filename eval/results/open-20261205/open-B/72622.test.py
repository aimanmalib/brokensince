import pytest
import pandas as pd


def test_from_coo_dense_index():
    sp = pytest.importorskip("scipy.sparse")
    matrix = sp.coo_matrix(([5.0, 7.0], ([0, 0], [2, 1])), shape=(2, 3))
    result = pd.Series.sparse.from_coo(matrix, dense_index=True)
    expected = [(i, j) for i in range(2) for j in range(3)]
    assert len(result.index) == 6
    assert sorted(result.index.tolist()) == expected
