import numpy as np
import pandas as pd


def test_pivot_margins_nan_in_other_value():
    df = pd.DataFrame({
        "Country": ["Spain", "Spain", "Spain", "France"],
        "Age": [27, 38, np.nan, 44],
        "Salary": [48000.0, 61000.0, 52000.0, 72000.0],
        "Purchased": ["Yes", "No", "No", "No"],
    })
    result = pd.pivot_table(df, index="Country", columns="Purchased",
                            values=["Salary", "Age"],
                            aggfunc={"Salary": "sum", "Age": "mean"},
                            margins=True)
    assert result.loc["Spain", ("Salary", "All")] == 161000.0
