from pandas import DataFrame


def test_loc_slice_dtype():
    df = DataFrame([["x", 10.0, 20.0], ["y", 30.0, 40.0]])
    result = df.loc[0, slice(1, 3)]
    assert result.dtype == "float64"
