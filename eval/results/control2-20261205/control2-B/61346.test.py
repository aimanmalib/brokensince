import pandas as pd

def test_loc_assign_str_over_datetime():
    df = pd.DataFrame({'foo': ['2025-04-23', '2025-04-22']})
    df['bar'] = pd.to_datetime(df['foo'], format='%Y-%m-%d')
    df.loc[:, 'bar'] = df.loc[:, 'bar'].dt.strftime('%Y%m%d')
    assert list(df['bar']) == ['20250423', '20250422']
