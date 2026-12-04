import pandas as pd

def test_rename_preserves_nullable_index():
    df = pd.DataFrame({"val": [1, 2, 3]}, index=pd.Index(pd.array([1, 2, 3], dtype="Int64"), name="id"))
    assert df.rename({1: 9}).index.dtype == df.index.dtype
