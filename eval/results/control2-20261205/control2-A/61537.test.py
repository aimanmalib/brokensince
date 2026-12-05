import pandas as pd

def test_iloc_row_upcast():
    df = pd.DataFrame({"Age": [25, 41, 30], "Result": [1.2, 0.5, 0.3]})
    # Row selection yields a single Series, which has one dtype; int+float -> float64
    assert df.iloc[0].dtype == "float64"
