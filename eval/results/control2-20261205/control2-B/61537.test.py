import pandas as pd

def test_iloc_row_dtype():
    df = pd.DataFrame({"Age": [25, 41, 30], "Result": [1.2, 0.5, 0.3]})
    # Documented: a row of mixed int/float columns is upcast to a common dtype (float64)
    assert df.iloc[0].dtype == "float64"
