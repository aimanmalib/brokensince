import pandas as pd


def test_sum_empty_mixed():
    df = pd.DataFrame({'col1': ['x', 'y', 'z'], 'col2': [1, 2, 3]})
    empty_df = df[df['col2'] > 5]
    result = empty_df.sum()
    assert result['col1'] == ''
    assert result['col2'] == 0
