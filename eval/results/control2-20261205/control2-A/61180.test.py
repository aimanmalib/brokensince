import pandas as pd

def test_fillna_after_merge():
    df1 = pd.DataFrame({'ID': range(10), 'Name': ['a', None] * 5})
    df2 = pd.DataFrame({'ID': range(5, 15), 'Age': [None, 20, 30, 40, 50] * 2})
    m = pd.merge(df1, df2, on='ID', how='outer')
    m['Name'].fillna('Unknown', inplace=True)
    m['Age'].fillna(0, inplace=True)
    assert m['Name'].isnull().sum() == 0
