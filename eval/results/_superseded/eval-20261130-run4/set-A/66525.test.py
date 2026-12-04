import pandas as pd
from io import BytesIO

DATA = b'a\n"x\x00y"\n"x\x00z"\n"x"\n'


def test_object():
    r = pd.read_csv(BytesIO(DATA), dtype=object, keep_default_na=False)["a"].tolist()
    assert r == ['x\x00y', 'x\x00z', 'x']


def test_category():
    r = pd.read_csv(BytesIO(DATA), dtype="category", keep_default_na=False)["a"].tolist()
    assert r == ['x\x00y', 'x\x00z', 'x']
