import pandas as pd

def test_none_key():
    dict_data = [
        {'fieldA': 'X', 'fieldB': 'Y', None: ['1000']},
        {'fieldA': 'Z', 'fieldB': '', None: ['900']}
    ]
    df = pd.DataFrame.from_records(dict_data)
    assert df.columns[2] is None
    assert df.iloc[0, 2] == ['1000']
    assert df.iloc[1, 2] == ['900']
