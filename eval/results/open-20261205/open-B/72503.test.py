import pandas as pd


def test_assign_self_column():
    df = pd.DataFrame({"self": [1, 2, 3]})
    df.assign(self=[4, 5, 6])
