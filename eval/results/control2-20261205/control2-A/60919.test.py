import pandas as pd
import datetime as dt


def test_merge_asof_preserves_index():
    left = pd.DataFrame({'left_date': pd.date_range(dt.date(2025, 1, 1), dt.date(2025, 1, 5))})
    left = left.drop([0, 1])
    right = pd.DataFrame({
        'right_date': pd.date_range(dt.date(2025, 1, 1), dt.date(2025, 1, 5)),
        'value': range(5)})
    merged = pd.merge_asof(left, right, left_on='left_date', right_on='right_date')
    assert merged.index.tolist() == [2, 3, 4]
