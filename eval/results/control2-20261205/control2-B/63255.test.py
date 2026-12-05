import pandas as pd

def test_where_keeps_na():
    t1 = pd.DataFrame({'c0': ['aa'], 'c1': ['bb']})
    result = t1.assign(c0_t1=lambda df: df['c0'].where(t1['c0'].isin(['c1']), other=pd.NA))
    assert result['c0_t1'].iloc[0] is pd.NA
