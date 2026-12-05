import pandas as pd


def test_merge_ordered_left_by_keeps_missing_group():
    left = pd.DataFrame({
        "group": ["A", None],
        "key": [1, 2],
        "left_value": [10, 20],
    })
    right = pd.DataFrame({
        "key": [1, 2],
        "right_value": [100, 200],
    })
    result = pd.merge_ordered(left, right, on="key", left_by="group", how="left")
    assert len(result) == len(left)
