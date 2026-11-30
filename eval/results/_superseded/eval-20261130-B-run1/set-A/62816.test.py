import pandas as pd

def test_unstack_sort_false():
    df = pd.DataFrame({
        "Department": ["HR", "HR", "Finance", "Finance", "IT", "IT", "Finance", "HR", "IT", "Finance"],
        "Gender": ["F", "M", "M", "F", "M", "F", "M", "F", "M", "F"],
        "Location": ["NY", "CA", "CA", "NY", "CA", "NY", "CA", "CA", "CA", "NY"],
    })
    s = df.value_counts(subset=["Department", "Gender", "Location"])
    expected = s.unstack(fill_value=0)
    result = s.unstack(fill_value=0, sort=False)
    result = result.loc[expected.index, expected.columns]
    assert result.values.tolist() == expected.values.tolist()
