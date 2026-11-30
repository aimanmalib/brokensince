import pandas as pd


def test_empty_sum_mixed():
    df = pd.DataFrame({'col1': ['x', 'y', 'z'], 'col2': [1, 2, 3]})
    empty_df = df[df['col2'] > 5]
    empty_df.sum()
