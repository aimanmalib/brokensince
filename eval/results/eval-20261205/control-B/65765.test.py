import numpy as np
import pandas as pd


def test_pivot_margins_multiple_values_nan_in_other_value():
    df = pd.DataFrame({
        "Country": ["France","Spain","Germany","Spain","Germany","France","Spain","France","Germany","France"],
        "Age": [44,27,30,38,40,35,np.nan,48,50,37],
        "Salary": [72000,48000,54000,61000,np.nan,58000,52000,79000,83000,67000],
        "Purchased": ["No","Yes","No","No","Yes","Yes","No","Yes","No","Yes"],
    })
    result = pd.pivot_table(df, index="Country", columns="Purchased",
                            values=["Salary", "Age"],
                            aggfunc={"Salary": "sum", "Age": "mean"}, margins=True)
    assert result.loc["Spain", ("Salary", "All")] == 161000.0
