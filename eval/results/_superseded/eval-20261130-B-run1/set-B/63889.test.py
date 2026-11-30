import pandas as pd

def test_none_column():
    dict_data = [
        {'fieldA': 'X', 'fieldB': 'Y', None: ['1000']},
        {'fieldA': 'Z', 'fieldB': '', None: ['900']},
    ]
    df = pd.DataFrame.from_records(dict_data)
    assert df[None].tolist() == [['1000'], ['900']]
