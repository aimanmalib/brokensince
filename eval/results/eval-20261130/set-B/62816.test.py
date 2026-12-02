import pandas as pd
import pandas._testing as tm


def test_unstack_sort_false_labels():
    df = pd.DataFrame({
        "Department": ["HR", "HR", "Finance", "Finance", "IT", "IT", "Finance", "HR", "IT", "Finance"],
        "Gender": ["F", "M", "M", "F", "M", "F", "M", "F", "M", "F"],
        "Location": ["NY", "CA", "CA", "NY", "CA", "NY", "CA", "CA", "CA", "NY"],
    })
    s = df.value_counts(subset=["Department", "Gender", "Location"])
    result = s.unstack(fill_value=0, sort=False)
    expected = s.unstack(fill_value=0, sort=True)
    result = result.reindex(index=expected.index, columns=expected.columns)
    tm.assert_frame_equal(result, expected)
